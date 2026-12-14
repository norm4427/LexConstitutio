/* Doctrine landing pages (#/doctrines, #/doctrines/<id>) and the home-page doctrine map. Loaded by app.js on first use.
   Data: data/doctrines-index.js (groups, names, counts; for the map) and data/doctrines.js (each doctrine's guide sections,
   cases, articles and stance camps), both from scripts/build_doctrines.py and scripts/doctrine_taxonomy.py.
   Stance views: Doctrine camps (descriptions written by Claude, labelled AI; leading opinions; AI-assigned camp labels
   for cases and articles once scripts/doctrine_stances.py has run), Interpretive method (the site's keyword topics plus
   AI labels), and Justices (Supreme Court Database vote lineups, data/votes.js). */
(function () {
  const C = window.LexCore;
  const { app, esc, fmt, hashFor, loadData, withData } = C;
  const GROUP_HUE = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'];
  const GROUP_HUE_DARK = ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263'];
  const CAMP_HUE = ['var(--ck0)', 'var(--ck1)', 'var(--ck2)'];   // the palette's first three slots (safe for any pairing), stepped per theme in styles-doctrines.css
  const SRC = { 1: 'Guide or leading opinion', 2: 'Topic tag (AI)', 4: 'Supreme Court Database issue', 8: 'Named in the summary' };
  const majors = X => X.d.filter(d => !d[6]), minorsOf = (X, pid) => X.d.filter(d => d[6] === pid);
  const AI_NOTE = '<span class="dc-ai" title="Written or assigned by an AI model (Claude or the local Qwen model) and spot-checked; it can be wrong.">AI</span>';

  const groupStyle = (G, gid) => { const i = G.findIndex(g => g[0] === gid); return `--g:${GROUP_HUE[i]};--gd:${GROUP_HUE_DARK[i]}`; };

  /* ---------------------------------------------------------------- the map (home page and index) */
  function mapHtml(X, big) {
    const max = Math.max(...majors(X).map(d => d[4] + d[5]));
    return `<div class="dmap${big ? ' dmap-big' : ''}" role="list">${X.groups.map(([gid, gname]) => {
      const ds = majors(X).filter(d => d[2] === gid);
      return `<section class="dmap-g" style="${groupStyle(X.groups, gid)}" role="listitem" aria-label="${esc(gname)}">
        <h3 class="dmap-gh"><i aria-hidden="true"></i>${esc(gname)}</h3>
        <div class="dmap-tiles">${ds.map(d => {
          const n = d[4] + d[5], k = Math.sqrt(n / max), w = Math.round(90 + 140 * k), h = Math.round(58 + 46 * k);
          return `<a class="dmap-t" href="#/doctrines/${esc(d[0])}" style="flex:${w} 1 ${w}px;min-height:${h}px" data-tip="${esc(d[3])}" data-n="${fmt(d[4])} cases · ${fmt(d[5])} articles">
            <b>${esc(d[1])}</b><span>${fmt(d[4])} cases · ${fmt(d[5])} articles</span></a>`;
        }).join('')}</div></section>`;
    }).join('')}</div>`;
  }
  // a tooltip beside the pointer with the doctrine's one-line description (tiles already show the counts)
  let tip;
  function wireTips(root) {
    if (!tip) { tip = document.createElement('div'); tip.className = 'dmap-tip'; tip.setAttribute('role', 'tooltip'); tip.hidden = true; document.body.appendChild(tip); }
    root.addEventListener('pointermove', e => {
      const t = e.target.closest('.dmap-t');
      if (!t || e.pointerType === 'touch') { tip.hidden = true; return; }
      tip.innerHTML = `<b>${t.querySelector('b').innerHTML}</b><span>${esc(t.dataset.tip)}</span><em>${esc(t.dataset.n)}</em>`;
      tip.hidden = false;
      const r = tip.getBoundingClientRect(), x = e.clientX + 14 + r.width > innerWidth ? e.clientX - r.width - 14 : e.clientX + 14;
      tip.style.left = Math.max(6, x) + 'px'; tip.style.top = Math.min(e.clientY + 14, innerHeight - r.height - 6) + 'px';
    });
    root.addEventListener('pointerleave', () => { tip.hidden = true; });
    addEventListener('hashchange', () => { if (tip) tip.hidden = true; }, { once: true });
  }
  function mountHome(el) {
    loadData('doctrines-index', 'DOCTRINES_INDEX').then(X => {
      if (!el.isConnected) return;
      el.innerHTML = `<div class="section-head"><div><h2>Explore by doctrine</h2><p>${majors(X).length} doctrines in ${X.groups.length} groups. Each tile is sized by how much material the site has on it; open one for its cases, articles, guide sections and the positions people take.</p></div><a class="link-arrow" href="#/doctrines">All doctrines →</a></div>${mapHtml(X)}`;
      wireTips(el);
    }).catch(() => { el.remove(); });
  }

  /* ---------------------------------------------------------------- index page */
  function viewIndex() {
    withData([['doctrines-index', 'DOCTRINES_INDEX']], X => {
      app.innerHTML = `<div class="fade-in"><div class="page-head">
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/learn">Learning</a><span>/</span><span>Doctrines</span></div>
        <h1>Doctrines</h1>
        <p>${majors(X).length} major doctrines of constitutional law, each with its leading cases, the scholarship, the Guide and advanced doctrine sections that teach it, and the camps people fall into, plus ${X.d.length - majors(X).length} narrower doctrines listed under them below. Tap a tile to open it.</p></div>
        <section class="section" style="padding-top:28px">${mapHtml(X, true)}</section>
        <section class="section"><div class="dlist">${X.groups.map(([gid, gname]) => `<div class="dlist-g" style="${groupStyle(X.groups, gid)}"><h2><i aria-hidden="true"></i>${esc(gname)}</h2><ul class="mini-list">${majors(X).filter(d => d[2] === gid).map(d => { const mn = minorsOf(X, d[0]); return `<li><a class="t" href="#/doctrines/${esc(d[0])}">${esc(d[1])}</a><div class="m">${esc(d[3])}</div>${mn.length ? `<div class="dl-minor">${mn.map(x => `<a href="#/doctrines/${esc(x[0])}" title="${esc(x[3])}">${esc(x[1])}</a>`).join('')}</div>` : ''}</li>`; }).join('')}</ul></div>`).join('')}</div>
        <p class="attrib">Doctrine descriptions are written by Claude (AI). Counts are the cases and articles linked on each page.</p></section></div>`;
      wireTips(app);
    });
  }

  /* ---------------------------------------------------------------- doctrine page */
  const caseLi = (D, cid, extra) => { const c = D.cases[cid]; if (!c) return ''; return `<li><a class="t" href="#/case/${esc(cid)}">${esc(c[0])}</a><div class="m">${[c[1], c[2]].filter(Boolean).map(esc).join(' · ')}${extra || ''}</div></li>`; };
  function artLi(a) {
    const cites = a.c != null && !a.rv ? ` · ${fmt(a.c)} citations` : '';
    const jn = (C.journalName && C.journalName(a.j)) || a.j;
    return `<li><a class="t" href="#/article/${encodeURIComponent(a.id)}">${esc(a.t)}</a><div class="m">${esc(a.a.slice(0, 3).join(', '))}${a.a.length > 3 ? ' et al.' : ''} · ${esc(jn)}${a.y ? ' ' + a.y : ''}${cites}${a.rv ? ' · Book review' : ''}</div></li>`;
  }
  const more = (id, n, shown) => n > shown ? `<button class="btn dc-more" data-more="${id}">Show ${fmt(Math.min(n - shown, 25))} more of ${fmt(n - shown)}</button>` : '';

  // Selected opinions, independent of keyword matches and the material list's ranking cutoff.
  // Use decision dates (not docket terms), U.S. Reports pinpoints and the Court's own words.
  const timelines = new Map([
    ['chevron', [
      { date: '1944-12-04', cid: '1940-1955/12', name: 'Skidmore v. Swift & Co.',
        topic: 'Weight of agency guidance', cite: '323 U.S. 134, 140',
        pdf: 'https://tile.loc.gov/storage-services/service/ll/usrep/usrep323/usrep323134/usrep323134.pdf',
        excerpts: ['power to persuade, if lacking power to control.'] },
      { date: '1984-06-25', cid: '1983/82-1005', name: 'Chevron U.S.A. Inc. v. Natural Resources Defense Council, Inc.',
        topic: 'When the statute is silent or ambiguous', cite: '467 U.S. 837, 843',
        pdf: 'https://tile.loc.gov/storage-services/service/ll/usrep/usrep467/usrep467837/usrep467837.pdf',
        excerpts: ['the question for the court is whether the agency’s answer is based on a permissible construction of the statute.'] },
      { date: '2001-06-18', cid: '2000/99-1434', name: 'United States v. Mead Corp.',
        topic: 'Does Chevron apply to tariff classifications?', cite: '533 U.S. 218, 221',
        pdf: 'https://tile.loc.gov/storage-services/service/ll/usrep/usrep533/usrep533218/usrep533218.pdf',
        excerpts: ['We agree that a tariff classification has no claim to judicial deference under Chevron',
          'the ruling is eligible to claim respect according to its persuasiveness.'] },
      { date: '2015-06-25', cid: '2014/14-114', name: 'King v. Burwell',
        topic: 'Who interprets the health insurance tax credit?', cite: '576 U.S. 473, 486',
        pdf: 'https://www.supremecourt.gov/opinions/boundvolumes/576US2PP_Web.pdf#page=58',
        excerpts: ['This is not a case for the IRS. It is instead our task to determine the correct reading of Section 36B.'] },
      { date: '2024-06-28', cid: '2023/22-451', name: 'Loper Bright Enterprises v. Raimondo',
        topic: 'What happens to Chevron and cases that relied on it?', cite: '603 U.S. 369, 412',
        pdf: 'https://www.supremecourt.gov/opinions/23pdf/603us1r54_o7jp.pdf',
        excerpts: ['Chevron is overruled.', 'we do not call into question prior cases that relied on the Chevron framework.'] },
    ]],
  ]);

  // Only the Guide and leading opinions (source bit 1) qualify. Keyword matches alone
  // can feature a doctrine without deciding it. Keep bespoke selections intact.
  function chronology(d, S, O, artById) {
    const cases = new Map(S.cases.map(c => [c.id, c]));
    const selected = timelines.get(d.id);
    const ids = new Set(selected ? selected.map(e => e.cid) : d.cases.filter(([, s]) => s & 1).map(([id]) => id));
    const events = [];
    for (const cid of ids) {
      const c = cases.get(cid);
      if (!c || !/^\d{4}-\d{2}-\d{2}$/.test(c.dec) || !Number.isFinite(Date.parse(c.dec))) continue;
      const special = selected && selected.find(e => e.cid === cid);
      const notes = d.camps.flatMap(camp => camp.ops.filter(([id, text]) => id === cid && text).map(([, text]) => text));
      // Require confirmation in the opinion and a distinct, earlier decision.
      const changes = O.pairs.filter(p => p.v === 2 && p.g[0] === cid && ids.has(p.o[0]) && cases.get(p.o[0])?.dec < c.dec);
      events.push({ cid, date: c.dec, name: c.n, cite: c.cit, pdf: c.pdf, ...special,
        notes: [...new Set(notes)], changes, holding: !special && c.h, summary: !special && !c.h && c.ds });
    }
    const articles = d.articles.map(id => artById.get(id)).filter(a => a && !a.rv && !a.cx && a.c > 0 && /^\d{4}$/.test(a.y))
      .sort((a, b) => b.c - a.c).slice(0, 5);
    // A year-only publication follows all decisions that year. Never invent a publication day.
    for (const a of articles) events.push({ article: a, date: String(a.y) });
    const key = e => e.article ? e.date + '-99' : e.date;
    return events.sort((a, b) => key(a).localeCompare(key(b)) || (a.cid || a.article.id).localeCompare(b.cid || b.article.id));
  }

  function renderTimeline(body, d, S, O, artById) {
    const events = chronology(d, S, O, artById);
    const format = new Intl.DateTimeFormat('en-US', { month: 'long', day: 'numeric', year: 'numeric', timeZone: 'UTC' });
    const articles = events.filter(e => e.article).length;
    const decisions = events.length - articles;
    function row(e) {
      const a = e.article;
      if (a) return `<li class="dc-paper">
        <time datetime="${esc(e.date)}">${esc(e.date)} · Article</time>
        <div><h2><a href="#/article/${encodeURIComponent(a.id)}">${esc(a.t)}</a></h2>
          <p class="dc-source">${esc(a.a.join(', '))} · ${esc(C.journalName?.(a.j) || a.j)} · ${fmt(a.c)} citations</p>
        </div></li>`;
      return `<li>
        <time datetime="${esc(e.date)}">${format.format(new Date(e.date))}</time>
        <div><h2><a href="#/case/${esc(e.cid)}">${esc(e.name)}</a></h2>
          ${e.topic ? `<p class="dc-topic">${esc(e.topic)}</p>` : ''}
          ${(e.excerpts || []).map(q => `<blockquote cite="${esc(e.pdf)}">“${esc(q)}”</blockquote>`).join('')}
          ${e.holding || e.summary ? `<p class="dc-summary">${esc(e.holding || e.summary)} <small>— ${e.holding ? 'Supreme Court holding' : 'Oyez'}</small></p>` : ''}
          ${e.changes.map(p => `<p class="dc-topic">Overruled${p.p ? ' in part' : ''} · <a href="#/case/${esc(p.o[0])}">${esc(p.o[1])}</a></p>`).join('')}
          ${e.notes.map(n => `<p class="dc-source">${esc(n)} ${AI_NOTE}</p>`).join('')}
          ${e.pdf ? `<a class="dc-opinion" href="${esc(e.pdf)}" target="_blank" rel="noopener">${esc(e.cite || 'Opinion')} · PDF</a>` : esc(e.cite || '')}
        </div></li>`;
    }
    body.innerHTML = `<section class="dc-timeline" aria-label="Decision timeline">
      <p class="dc-lede">${decisions} selected Supreme Court decision${decisions === 1 ? '' : 's'}${timelines.has(d.id) ? ' in the Court’s own words' : d.parent ? ' from this doctrine’s AI-selected leading cases' : ' from the Guide and leading opinions'}. ${articles ? 'The most cited articles on this page appear after the decisions in their publication year.' : ''}</p>
      ${articles ? `<label class="dc-filter"><input type="checkbox"> Decisions only</label>` : ''}
      <ol role="list">${events.map(row).join('')}</ol>
      <p class="attrib">Decision dates and opinions from the Supreme Court case index. Oyez descriptions are CC BY-NC. Selected overrulings confirmed in opinion text come from the <a href="#/overruled">precedent table</a> (Constitution Annotated and Wikipedia, CC BY-SA). Article counts from OpenAlex. The timeline is selective and does not establish current law.</p>
    </section>`;
    body.querySelector('.dc-filter input')?.addEventListener('change', event => {
      body.querySelector('ol').innerHTML = events.filter(e => !event.target.checked || !e.article).map(row).join('');
    });
  }

  function view(id, params) {
    const specs = [['doctrines', 'DOCTRINES']];
    if (params.get('by') === 'timeline') specs.push(['scotus', 'SCOTUS'], ['overruled', 'OVERRULED']);
    withData(specs, (D, S, O) => {
      const d = D.d.find(x => x.id === id);
      if (!d) { app.innerHTML = '<div class="prose"><h1>Doctrine not found</h1><p><a href="#/doctrines">All doctrines →</a></p></div>'; return; }
      const events = timelines.has(d.id) || d.cases.some(([, s]) => s & 1);
      const tabs = [['', 'Material']];
      if (events) tabs.push(['timeline', 'Timeline']);
      if (d.camps.length) tabs.push(['camps', 'Doctrine camps']);
      tabs.push(['method', 'Interpretive method'], ['justices', 'Justices']);
      const by = tabs.some(([k]) => k === params.get('by')) ? params.get('by') : '';
      const parent = d.parent && D.d.find(x => x.id === d.parent), minors = D.d.filter(x => x.parent === d.id);
      const gname = (D.groups.find(g => g[0] === d.group) || [0, ''])[1];
      const artById = C.articleById || (C.articleById = new Map(C.articleList().map(a => [a.id, a])));
      const tab = (k, t) => `<a href="${hashFor('doctrines/' + d.id, k ? { by: k } : {})}" class="${by === k ? 'on' : ''}"${by === k ? ' aria-current="page"' : ''}>${t}</a>`;
      const cornerNames = C.CORNER_NAMES || {};
      const study = [
        ...d.guide.map(([g, t]) => `<a class="dc-study" href="#/guide/${esc(g)}"><small>Beginner's Guide</small><b>${esc(t)}</b></a>`),
        ...d.adv.map(([a, t, p]) => `<a class="dc-study" href="#/doctrine/${esc(a)}"><small>Advanced doctrine · ${esc(p.replace(/^[IVXL]+\.\s*/, ''))}</small><b>${esc(t.replace(/^[A-Z]\d?\.\s*/, ''))}</b></a>`),
        ...d.corner.map(c => `<a class="dc-study" href="#/corner/${esc(c)}"><small>Originalist's Corner</small><b>${esc(cornerNames[c] || c)}</b></a>`),
      ].join('');
      app.innerHTML = `<div class="fade-in dc" style="${groupStyle(D.groups, d.group)}"><div class="page-head">
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/doctrines">Doctrines</a><span>/</span>${parent ? `<a href="#/doctrines/${esc(parent.id)}">${esc(parent.name)}</a>` : `<span>${esc(gname)}</span>`}</div>
        <h1>${esc(d.name)}</h1>
        <p class="dc-blurb">${esc(d.blurb)} ${AI_NOTE}</p>
        <div class="dc-counts"><span><b>${fmt(d.nCases)}</b> cases</span><span><b>${fmt(d.nArticles)}</b> articles</span>${d.camps.length ? `<span><b>${d.camps.length}</b> camps</span>` : ''}${parent ? `<span>Part of <a href="#/doctrines/${esc(parent.id)}">${esc(parent.name)}</a></span>` : ''}</div>
        ${minors.length ? `<div class="dc-minors"><span>Narrower doctrines</span>${minors.map(x => `<a class="chip" href="#/doctrines/${esc(x.id)}" title="${esc(x.blurb)}">${esc(x.name)}</a>`).join('')}</div>` : ''}
        ${study ? `<div class="dc-studyrow">${study}</div>` : ''}
        <div class="dc-by"><span>Organize by</span><nav class="seg${events ? ' dc-with-timeline' : ''}" aria-label="Organize by">${tabs.map(([k, t]) => tab(k, t)).join('')}</nav></div>
      </div><div class="section dc-body" id="dc-body"></div></div>`;
      const body = document.getElementById('dc-body');
      if (by === 'timeline') renderTimeline(body, d, S, O, artById);
      else if (by === 'camps') renderCamps(body, D, d, artById);
      else if (by === 'method') renderMethod(body, D, d, artById);
      else if (by === 'justices') renderJustices(body, D, d);
      else renderMaterial(body, D, d, artById, params);
    });
  }

  function renderMaterial(body, D, d, artById, params) {
    const f = +params.get('src') || 0;
    const cases = d.cases.filter(([, s]) => !f || (s & f));
    const key = d.cases.filter(([, s]) => s & 1).map(x => x[0]);
    const rest = cases.filter(([, s]) => f || !(s & 1));
    const arts = d.articles.map(a => artById.get(a)).filter(Boolean);
    const cur = arts.slice(0, d.nCurArt), other = arts.slice(d.nCurArt);
    const srcChip = (v, t) => `<a class="chip${f === v ? ' on' : ''}" href="${hashFor('doctrines/' + d.id, v ? { src: v } : {})}">${t}</a>`;
    const state = { cases: 25, arts: 20 };
    const casesHtml = () => rest.slice(0, state.cases).map(([cid, s]) => caseLi(D, cid, ` · <span class="dc-src">${[1, 2, 4, 8].filter(b => s & b).map(b => SRC[b]).join(', ')}</span>`)).join('');
    body.innerHTML = `<div class="dc-cols">
      <div><h2>Cases</h2>
        <div class="chip-row" data-keep-scroll>${srcChip(0, 'All')}${srcChip(1, d.parent ? 'Leading cases' : 'Guide & leading')}${d.parent ? srcChip(8, 'Named in the summary') : srcChip(2, 'Topic tags (AI)') + srcChip(4, 'Supreme Court Database')}</div>
        ${!f && key.length ? `<h3 class="dc-h3">Key cases</h3><ul class="mini-list">${key.map(cid => caseLi(D, cid)).join('')}</ul>${rest.length ? '<h3 class="dc-h3">More cases, most cited first</h3>' : ''}` : ''}
        <ul class="mini-list" id="dc-cases">${casesHtml()}</ul>${more('cases', rest.length, state.cases)}
        ${d.nCases > d.cases.length ? `<p class="muted-line">Showing the ${fmt(d.cases.length)} most cited of ${fmt(d.nCases)}.</p>` : ''}
      </div>
      <div><h2>Articles</h2>
        ${cur.length ? `<h3 class="dc-h3">Reading list</h3><ul class="mini-list">${cur.map(artLi).join('')}</ul><h3 class="dc-h3">More scholarship, most cited first</h3>` : ''}
        ${arts.length ? '' : '<p class="muted-line">No article in the index names this doctrine in its title or abstract yet.</p>'}
        <ul class="mini-list" id="dc-arts">${other.slice(0, state.arts).map(artLi).join('')}</ul>${more('arts', other.length, state.arts)}
        <p class="muted-line"><a href="${hashFor('search', { q: d.name.replace(/&/g, ' ') })}">Search all articles for “${esc(d.name)}” →</a></p>
      </div></div>
      ${d.parent ? `<p class="attrib">Leading cases chosen by Claude (AI); more cases are those whose summary (supremecourt.gov holding or Oyez description) names the doctrine, within ${esc((D.d.find(x => x.id === d.parent) || {}).name || '')} or flagged constitutional, ranked by citation PageRank (Caselaw Access Project; CourtListener). Articles: titles, or abstracts, that name the doctrine; citation counts from OpenAlex. Updated ${esc(D.generated)}.</p>` : `<p class="attrib">Cases come from the Guide and advanced doctrine lists, the case topic tags (assigned by a local AI model) and the Supreme Court Database issue codes (Spaeth et al.), and are ranked by citation PageRank (Caselaw Access Project; CourtListener). Articles are the Guide's reading lists, then articles whose title, or abstract, names the doctrine; citation counts from OpenAlex. Updated ${esc(D.generated)}.</p>`}`;
    body.addEventListener('click', e => {
      const b = e.target.closest('[data-more]'); if (!b) return;
      if (b.dataset.more === 'cases') { state.cases += 25; document.getElementById('dc-cases').innerHTML = casesHtml(); b.outerHTML = more('cases', rest.length, state.cases); }
      else { state.arts += 25; document.getElementById('dc-arts').innerHTML = other.slice(0, state.arts).map(artLi).join(''); b.outerHTML = more('arts', other.length, state.arts); }
    });
  }

  function renderCamps(body, D, d, artById) {
    const L = d.lab || {}, hasLab = L.c || L.a;
    const imp = cid => (D.cases[cid] || [0, 0, 0, 0])[3];
    const inCamp = (map, k) => Object.entries(map || {}).filter(([, v]) => v === k).map(([x]) => x);
    const card = (cp, i) => {
      const cs = inCamp(L.c, cp.id).sort((a, b) => imp(b) - imp(a)), as = inCamp(L.a, cp.id).map(a => artById.get(a)).filter(Boolean).sort((a, b) => (b.c || 0) - (a.c || 0));
      return `<section class="dc-camp" style="--c:${CAMP_HUE[i]}">
        <h3>${esc(cp.name)}</h3>
        <p>${esc(cp.desc)} ${AI_NOTE}</p>
        ${cp.ops.length ? `<h4>Leading opinions</h4><ul class="mini-list">${cp.ops.map(([cid, note]) => caseLi(D, cid, note ? ` · <i>${esc(note)}</i>` : '')).join('')}</ul>` : ''}
        ${cp.who.length ? `<h4>Associated with</h4><p class="dc-who">${cp.who.map(w => `<a href="${hashFor('search', { q: w })}">${esc(w)}</a>`).join(' · ')}</p>` : ''}
        ${hasLab ? `<h4>Cases sorted here ${AI_NOTE} <span class="n">${cs.length}</span></h4><ul class="mini-list">${cs.slice(0, 8).map(cid => caseLi(D, cid)).join('') || '<li class="muted-line">None</li>'}</ul>
          <h4>Articles sorted here ${AI_NOTE} <span class="n">${as.length}</span></h4><ul class="mini-list">${as.slice(0, 8).map(artLi).join('') || '<li class="muted-line">None</li>'}</ul>` : ''}
      </section>`;
    };
    body.innerHTML = `<p class="dc-lede">The main positions people take on ${esc(d.name)}. The descriptions are short summaries written by Claude (AI), not holdings; the leading opinions are the ones most often cited for each view, and the opinion meant is named when it is not the Court's.</p>
      <div class="dc-camps">${d.camps.map(card).join('')}</div>
      ${hasLab ? '' : `<p class="dc-pending">No case or article on this page states a position on these camps clearly enough to sort.</p>`}
      <p class="attrib">Camp descriptions and the names associated with each camp: Claude (AI), from the opinions and the scholarship. Case and article camp labels: Claude (AI), for the most cited cases and articles on this doctrine, each backed by a phrase from the summary or abstract and spot-checked; most items are left unsorted when their position is not clear.</p>`;
  }

  function renderMethod(body, D, d, artById) {
    // Two kinds of signal, kept apart: Claude's labels say an article ARGUES FROM original meaning; the site's keyword
    // topics only say what an article DISCUSSES (a critique of originalism carries the Originalism topic too).
    const L = d.lab || {};
    const argues = Object.keys(L.m || {}).filter(a => L.m[a] === 'originalism');
    const disc = k => d.articles.filter(a => (d.method[a] || []).includes(k) && !argues.includes(a));
    const col = (ids, h, p, i, ai) => { const as = ids.map(a => artById.get(a)).filter(Boolean).sort((a, b) => (b.c || 0) - (a.c || 0));
      return `<section class="dc-camp" style="--c:${CAMP_HUE[i]}"><h3>${h} <span class="n">${as.length}</span></h3><p>${p}${ai ? ' ' + AI_NOTE : ''}</p><ul class="mini-list">${as.slice(0, 15).map(artLi).join('') || '<li class="muted-line">None on this doctrine yet.</li>'}</ul></section>`; };
    body.innerHTML = `<p class="dc-lede">The scholarship on ${esc(d.name)} and the interpretive approaches. The first column lists articles that argue from original meaning; the other two list articles that discuss an approach, whichever side they take. See <a href="#/doctrines/interpretation">Constitutional interpretation</a> for the approaches themselves.</p>
      <div class="dc-camps">${col(argues, 'Argues from original meaning', 'Articles that make an originalist or textualist argument, judged from the abstract of the most cited articles.', 0, true)}${col(disc('originalism'), 'Discusses originalism', 'Articles tagged with the Originalism topic, for or against.', 1)}${col(disc('living'), 'Discusses living or common-good constitutionalism', 'Articles tagged with the Living & Common-Good Constitutionalism topic, for or against.', 2)}</div>
      <p class="attrib">First column: Claude (AI), reading the abstracts of the most cited articles, each label backed by a phrase from the abstract and spot-checked. Other columns: the site’s article topics, assigned from each article’s title, abstract and subject keywords.</p>`;
  }

  function renderJustices(body, D, d) {
    body.innerHTML = '<div class="loading"><div class="spinner"></div><p>Loading the votes…</p></div>';
    loadData('votes', 'VOTES').then(V => {
      if (!body.isConnected) return;
      const L = d.lab || {}, camps = d.camps;
      const rows = new Map();
      const get = i => { if (!rows.has(i)) rows.set(i, { i, n: 0, maj: 0, dis: 0, wm: [], wd: [], dissents: [], camp: {} }); return rows.get(i); };
      let nc = 0;
      for (const [cid] of d.cases) {
        const r = V.c[cid]; if (!r) continue; nc++;
        const lab = L.c && L.c[cid], other = lab && camps.length === 2 ? camps.find(c => c.id !== lab).id : null;
        for (const [i, f] of r[2]) { const x = get(i); x.n++; x.maj++; if (f === 1) x.wm.push(cid); if (lab) x.camp[lab] = (x.camp[lab] || 0) + 1; }
        for (const [i, f] of r[3]) { const x = get(i); x.n++; x.dis++; x.dissents.push(cid); if (f === 3) x.wd.push(cid); if (other) x.camp[other] = (x.camp[other] || 0) + 1; }
      }
      const list = [...rows.values()].filter(x => x.n >= 3).sort((a, b) => b.n - a.n);
      const hasCamp = L.c && camps.length === 2;
      const bar = x => { const t = camps.reduce((s, c) => s + (x.camp[c.id] || 0), 0); if (t < 3) return `<span class="muted-line" style="font-size:12px">${t ? t + ' sorted vote' + (t === 1 ? '' : 's') + ', too few' : '–'}</span>`;
        return `<span class="dj-bar-w"><span class="dj-bar" role="img" aria-label="${camps.map(c => `${c.name}: ${x.camp[c.id] || 0}`).join(', ')}">${camps.map((c, k) => `<i style="flex:${x.camp[c.id] || 0};background:${CAMP_HUE[k]}"></i>`).join('')}</span><small>${camps.map(c => x.camp[c.id] || 0).join(' · ')}</small></span>`; };
      const imp = cid => (D.cases[cid] || [0, 0, 0, 0])[3];
      body.innerHTML = `<p class="dc-lede">How each justice voted in this doctrine's ${fmt(nc)} cases with a recorded lineup${hasCamp ? ', and which camp their votes supported' : ''}. Justices with fewer than three votes here are left out. Open a row for the dissents and opinions.</p>
        ${hasCamp ? `<p class="dj-legend">${camps.map((c, k) => `<span><i style="background:${CAMP_HUE[k]}"></i>${esc(c.name)}</span>`).join('')}</p><p class="dj-note">Only cases sorted into a camp count: the leading opinions, and the most cited cases sorted by Claude ${AI_NOTE}. A majority vote counts for the case's camp, a dissent for the other. Shown when a justice has 3 or more.</p>` : ''}
        <div class="dj-table" role="table" aria-label="Justices' votes">
          <div class="dj-row dj-head" role="row"><span role="columnheader">Justice</span><span role="columnheader">Votes</span><span role="columnheader">In dissent</span><span role="columnheader">Wrote</span>${hasCamp ? '<span role="columnheader">Camp</span>' : ''}</div>
          ${list.map(x => { const j = V.j[x.i] || ['?', ''];
            return `<details class="dj-d"><summary class="dj-row" role="row"><span role="cell"><b>${esc(j[0])}</b></span><span role="cell">${x.n}</span><span role="cell">${x.dis} <small>(${Math.round(100 * x.dis / x.n)}%)</small></span><span role="cell">${x.wm.length} for the Court · ${x.wd.length} dissent${x.wd.length === 1 ? '' : 's'}</span>${hasCamp ? `<span role="cell">${bar(x)}</span>` : ''}</summary>
              <div class="dj-more">${j[1] ? `<p><a href="#/justice/${esc(j[1])}">Justice page →</a></p>` : ''}
                ${x.wm.length ? `<h4>Wrote for the Court</h4><ul class="mini-list">${x.wm.sort((a, b) => imp(b) - imp(a)).slice(0, 10).map(c => caseLi(D, c)).join('')}</ul>` : ''}
                ${x.dissents.length ? `<h4>In dissent</h4><ul class="mini-list">${x.dissents.sort((a, b) => imp(b) - imp(a)).slice(0, 10).map(c => caseLi(D, c, x.wd.includes(c) ? ' · wrote the dissent' : '')).join('')}</ul>` : ''}
              </div></details>`; }).join('')}
        </div>
        <p class="attrib">Votes: ${esc(V.src)}.</p>`;
    }).catch(e => { body.innerHTML = `<p class="muted-line">Couldn't load the votes (${esc(e.message)}).</p>`; });
  }

  window.LexDoctrines = { mountHome, viewIndex, view };
})();
