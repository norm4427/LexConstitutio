/* Statutes > Acts of Congress (PLANS/duet-statutory-research.md): one page for every law the U.S. Code's source credits
   and notes name, generated from data (scripts/build_acts.py), never written by hand.
   Routes: #/acts[?q=<name>&l=<letter>]          find an act by its name, short title, acronym or popular name
           #/act/<law id>[/<part>][?tab=]       an act (or one titled part of it: #/act/pl-92-318/title-ix)
             tabs: overview, sections, amendments, regs, cases, articles
   Law ids: pl-92-318 (Pub. L. 92-318), 1946-06-11-ch324 (Act of June 11, 1946, ch. 324), rs (Revised Statutes).
   Data, on the statutes R2 mirror next to the Code (gzip-encoded): usc/data/acts-find.js and acts-find-more.js (USC_ACTS_FIND, the names) and
   usc/acts/<n>.js (USC_ACTS, 256 files; a law is in file fnv1a(id) % 256). Also used by app-code.js (the "Part of"
   panel on each section page, act results in the Code search) and app-search.js (acts in the site search).
   What is authoritative and what is not is said on the page: Code sections, source credits and notes are the Law
   Revision Counsel's; popular names in data/acts/aliases.json are hand-kept with their source; acronyms made from the
   initials of a short title are marked as such. */
(function () {
  'use strict';
  const C = window.LexCore;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n || 0).toLocaleString('en-US');
  const R2 = 'https://statutes.lexconstitutio.com/usc/';
  const LOCALHOST = /^(localhost|127\.0\.0\.1)$/.test(location.hostname);
  const base = () => window.USC_ACTS_BASE || R2;
  const NB = 256;

  /* ------------------------------------------------------------ loading */
  const pend = {};
  function script(url, get) {
    const v = get();
    if (v) return Promise.resolve(v);
    if (!pend[url]) pend[url] = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = url;
      s.onload = () => { const x = get(); if (x) res(x); else { delete pend[url]; rej(new Error('Empty data file')); } };
      s.onerror = () => { delete pend[url]; rej(new Error('The acts data could not be loaded right now.')); };
      document.body.appendChild(s);
    });
    return pend[url];
  }
  const V = () => 'v=' + (window.LC_VER || '');
  const local = (name, get) => LOCALHOST
    ? script(`data/usc/${name}.js?${V()}`, get).catch(() => script(`${base()}data/${name}.js?${V()}`, get))
    : script(`${base()}data/${name}.js?${V()}`, get);
  function fnv(s) {
    let h = 0x811c9dc5;
    for (const b of new TextEncoder().encode(s)) { h ^= b; h = Math.imul(h, 0x01000193) >>> 0; }
    return h >>> 0;
  }
  const bucketOf = law => fnv(law) % NB;
  const bucket = b => LOCALHOST && window.USC_ACTS_LOCAL
    ? script(`${window.USC_ACTS_LOCAL}${b}.js?${V()}`, () => (window.USC_ACTS || {})[b])
    : script(`${base()}acts/${b}.js?${V()}`, () => (window.USC_ACTS || {})[b]);
  const law = id => bucket(bucketOf(id)).then(B => B[id] || null);
  // an act's defined terms (usc/acts-terms/<n>.js, same file numbers): {df: [[term, section, paragraph, scope, text]],
  // du: {section: [df index]}}
  const termsOf = id => script(`${base()}acts-terms/${bucketOf(id)}.js?${V()}`, () => (window.USC_ACT_TERMS || {})[bucketOf(id)])
    .then(B => B[id] || null).catch(() => null);
  // every section of a law and where it went (usc/acts-t3/<n>.js, same file numbers; scripts/usc_tables.py):
  // {l, d, s, mj, r: [[act section, Stat. page, Code title, Code sections, status]]}
  const tableOf = id => script(`${base()}acts-t3/${bucketOf(id)}.js?${V()}`, () => (window.USC_T3 || {})[bucketOf(id)]).then(B => B[id] || null).catch(() => null);
  /* The names come in two files: acts-find, and acts-find-more with the Popular Name Tool's "... Act" names, which a search
     loads only when it says act, law, amendments or resolution. */
  const ACT_WORD = /\b(acts?|laws?|amendments?|resolutions?)\b/i;
  const FIND = {};
  const finder = q => {
    const all = q === undefined || ACT_WORD.test(q), k = all ? 'all' : 'main';
    if (FIND.all || FIND[k]) return Promise.resolve(FIND.all || FIND[k]);
    return Promise.all([local('acts-find', () => window.USC_ACTS_FIND), C.loadData('act-aliases', 'ACT_ALIASES').catch(() => []),
      all ? local('acts-find-more', () => window.USC_ACTS_FIND_MORE).catch(() => null) : null])
      .then(([F, more, M]) => (FIND[k] = prepFind(M ? Object.assign({}, F, { rows: F.rows.concat(M.rows) }) : F, more)));
  };

  /* ------------------------------------------------------------ names and matching */
  const norm = s => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’'`]/g, '')
    .replace(/&/g, ' and ').replace(/§/g, ' section ').replace(/[^a-z0-9]+/g, ' ').trim().replace(/^the /, '');
  // "civil rights act of 1964" -> "civil rights act"; a section number ("section 1983") is not a year
  const short = s => s.replace(/ of (1[7-9]|20)\d\d$/, '').replace(/( act) (1[7-9]|20)\d\d$/, '$1');
  // more: names of single sections kept in data/acts/aliases.json that the mirror's list may not have yet
  function prepFind(F, more) {
    const have = new Set(F.rows.map(r => r[0].toLowerCase() + '|' + r[1]));
    const exact = new Map(), rows = F.rows.concat((more || []).filter(r => !have.has(r[0].toLowerCase() + '|' + r[1])));
    rows.forEach((r, i) => {
      for (const k of new Set([norm(r[0]), short(norm(r[0])), r[3] === 'o' ? norm(r[0].replace(/\s*\([^)]*\)\s*$/, '')) : ''])) {   // "Dawes Act (Indians)" is what "Dawes Act" means
        if (!k) continue;
        if (!exact.has(k)) exact.set(k, []);
        exact.get(k).push(i);
      }
    });
    return { F, rows, exact, toks: rows.map(r => norm(r[0]).split(' ')) };
  }
  // the kinds of name, as the page explains them
  const KINDS = { o: 'Name in the Popular Name Tool', s: 'Short title (the Code’s notes)', t: 'Short title of a part of this law', c: 'Popular name', p: 'Titled part (from the source credits)', a: 'Initials of the short title', x: 'Popular name of a Code section', r: 'Name the Code’s text uses' };
  /* Names for a query, best first: [{row, score, how}]. Exact names and hand-kept aliases first ("Title IX", "Obamacare",
     "RFRA", "Section 1983"), then names holding every word of the query as the start of one of their words. */
  function match(FX, q, n) {
    const nq = norm(q);
    if (!nq) return [];
    const out = [], seen = new Set();
    const add = (i, score, how) => {
      const r = FX.rows[i], key = r[1] + '|' + r[2], same = r[1] + '|=' + norm(r[0]);
      if (seen.has(key) || seen.has(same)) return;   // one row per law and part, and one per name of a law
      seen.add(key); seen.add(same); out.push({ row: r, score, how });
    };
    // the full name before its short form ("Civil Rights Act of 1964" before every "Civil Rights Act of ..."), hand-kept
    // names and short titles before initials
    const KB = { c: 3, s: 2, t: 2, x: 2, o: 1.5, p: 1, r: 1, a: 0 };
    for (const i of FX.exact.get(nq) || []) if (norm(FX.rows[i][0]) === nq) add(i, 110 + KB[FX.rows[i][3]] + FX.rows[i][4] / 100, 'exact');
    for (const k of [nq, short(nq)]) for (const i of FX.exact.get(k) || []) add(i, 100 + KB[FX.rows[i][3]] + FX.rows[i][4] / 100, 'exact');
    const qt = nq.split(' ').filter(w => w && !['of', 'the', 'act', 'and'].includes(w) || nq.split(' ').length === 1);
    if (qt.length && nq.length >= 3) {
      const scored = [];
      FX.toks.forEach((tk, i) => {
        if (!qt.every(w => tk.some(t => t.startsWith(w)))) return;
        const cover = qt.length / Math.max(qt.length, tk.filter(t => !['of', 'the', 'and'].includes(t) && !/^\d{4}$/.test(t)).length);
        scored.push([i, 40 + 30 * cover + FX.rows[i][4] / 4]);
      });
      scored.sort((a, b) => b[1] - a[1]);
      for (const [i, s] of scored.slice(0, 80)) add(i, s, 'words');
    }
    out.sort((a, b) => b.score - a.score);
    return out.slice(0, n || 30);
  }

  /* ------------------------------------------------------------ labels */
  const ROM = s => s.toUpperCase();
  function partLabel(slug) {
    if (!slug) return '';
    return slug.split('/').map(p => {
      const m = /^(div|title|subtitle|part|subpart|ch)-(.+)$/.exec(p);
      if (!m) return p;
      const v = m[1] === 'title' || m[1] === 'div' || m[1] === 'subtitle' || m[1] === 'part' ? ROM(m[2]) : m[2];
      return { div: 'Division', title: 'Title', subtitle: 'Subtitle', part: 'Part', subpart: 'Subpart', ch: 'Chapter' }[m[1]] + ' ' + v;
    }).join(', ');
  }
  const ord = n => n + (n % 100 >= 11 && n % 100 <= 13 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th');
  const dateStr = d => d ? (C && C.fmtDate ? C.fmtDate(d) : d) : '';
  const tkCite = tk => { const i = tk.indexOf('/'); const t = tk.slice(0, i), k = tk.slice(i + 1); return `${t.replace(/a$/, '')} U.S.C. ${/^plan-/.test(k) ? 'App. ' + k : '§ ' + k}`; };
  const tkHref = (tk, tab) => { const i = tk.indexOf('/'); return `#/code/${tk.slice(0, i)}/${encodeURIComponent(tk.slice(i + 1))}${tab ? '?tab=' + tab : ''}`; };
  const actHref = (id, slug, tab) => `#/act/${encodeURIComponent(id)}${slug ? '/' + slug : ''}${tab && tab !== 'overview' ? '?tab=' + tab : ''}`;
  // "Pub. L. 92–318" -> pl-92-318; "Act of June 11, 1946, ch. 324" -> 1946-06-11-ch324; "R.S. §1979" -> rs (mirrors usc_credits.py)
  const MON = { Jan: 1, Feb: 2, Mar: 3, Apr: 4, May: 5, June: 6, July: 7, Aug: 8, Sept: 9, Oct: 10, Nov: 11, Dec: 12 };
  const pad = n => String(n).padStart(2, '0');
  function lawIdOf(text) {
    const s = String(text || '').replace(/<[^>]+>/g, '').replace(/[\u202f\u00a0]/g, ' ');
    const re = /Pub\.\s*L\.\s*(\d{1,3})[–‑-](\d{1,4})|(Jan|Feb|Mar|Apr|May|June|July|Aug|Sept|Oct|Nov|Dec)\.?\s+(\d{1,2}),\s+(\d{4}),\s+ch\.\s*(\d+[A-Za-z]?)|R\.\s?S\.\s*§/;
    const m = re.exec(s);
    if (!m) return null;
    if (m[1]) return `pl-${m[1]}-${m[2]}`;
    if (m[3]) return `${m[5]}-${pad(MON[m[3]])}-${pad(m[4])}-ch${m[6].toLowerCase()}`;
    return 'rs';
  }
  // the first law a source credit names (the act the section belongs to) and the one after "as added", if any
  function creditLaws(src) {
    const s = String(src || '').replace(/<[^>]+>/g, '').replace(/[\u202f\u00a0]/g, ' ').replace(/^\(/, '');
    const first = s.split(';')[0];
    const base = lawIdOf(first);
    const am = /\bas added(?: and amended)?\s+(.*)$/.exec(first);
    return { base, added: am ? lawIdOf(am[1]) : null };
  }
  // a part's page is headed by its full popular form ("Title IX of the Education Amendments of 1972"), then a hand-kept
  // name, then its own short title; a law with no name by its citation, or for a positive-law title, what it enacted
  const nameOf = (rec, slug) => {
    if (!rec) return '';
    if (slug) {
      const rank = x => /^Title [IVXLC]+ of the /.test(x[0]) ? 0 : x[2] === 'c' ? 1 : x[2] === 's' ? 2 : 3;
      const n = (rec.nm || []).filter(x => x[1] === slug && x[2] !== 'a').sort((a, b) => rank(a) - rank(b) || b[0].length - a[0].length)[0];
      return n ? n[0] : `${partLabel(slug)} of ${rec.nm0 || rec.l}`;
    }
    return rec.nm0 || (rec.pos ? `${rec.l} (enacting Title ${rec.pos.join(', ')})` : rec.l);
  };
  const lawCite = rec => [rec.l, rec.s].filter(Boolean).join(', ');
  const ln = (rec, id) => (rec.ln || {})[id];
  const lnName = (rec, id) => { const x = ln(rec, id); return x ? (x[0] || x[1]) : id.replace(/^pl-(\d+)-(\d+)$/, 'Pub. L. $1–$2'); };
  // Statutes at Large and public law links at GovInfo (the slip law text from the 104th Congress)
  const statUrl = s => { const m = /^(\d+)[A-Z]? Stat\. (\d+)/.exec(s || ''); return m ? `https://www.govinfo.gov/link/statute/${m[1]}/${m[2]}` : ''; };
  const plUrl = id => { const m = /^pl-(\d+)-(\d+)$/.exec(id); return m && +m[1] >= 104 ? `https://www.govinfo.gov/link/plaw/${m[1]}/public/${m[2]}` : ''; };
  const legFile = id => { const m = /^pl-(\d+)-(\d+)$/.exec(id); if (m) return `${m[1]}-${m[2]}`; const c = /^(\d{4}-\d\d-\d\d)-ch(\w+)$/.exec(id); return c ? `${c[1]}_ch_${c[2]}` : ''; };

  function rangeHtml(rg) {
    return (rg || []).map(([t, a, b, n]) => `<a href="${tkHref(t + '/' + a)}">${esc(t.replace(/a$/, ''))} U.S.C. ${a === b ? '§ ' + esc(a) : `§§ ${esc(a)}–${esc(b)}`}</a>${n > 1 ? ` <span class="muted">(${fmt(n)} sections)</span>` : ''}`).join('<br>');
  }
  const rangeCount = rg => (rg || []).reduce((a, r) => a + r[3], 0);

  /* ------------------------------------------------------------ #/acts */
  function head(crumbs, h1, intro) {
    return `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/code">Statutes</a><span>/</span>${crumbs}</div><h1>${h1}</h1>${intro ? `<p>${intro}</p>` : ''}${C.codeTabs ? C.codeTabs() : ''}</div>`;
  }
  function viewIndex(params) {
    const app = C.app, q = (params.get('q') || '').trim(), letter = (params.get('l') || '').toUpperCase();
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    finder().then(FX => {
      document.title = 'Acts of Congress by name · Lex Constitutio';
      const named = FX.rows.filter(r => !r[2] && 'scto'.includes(r[3]) && !/^code:/.test(r[1]));
      let body;
      if (q) {
        const hits = match(FX, q, 60);
        body = hits.length ? `<ul class="code-hits act-hits">${hits.map(h => hitRow(h.row, h.how === 'exact')).join('')}</ul>` : `<p class="muted-line">No act goes by that name. Try fewer words, the act's short title, or search the <a href="#/code?q=${encodeURIComponent(q)}">Code's headings</a>.</p>`;
      } else if (letter) {
        const seen = new Set(), list = named.filter(r => r[0].toUpperCase().startsWith(letter) && !seen.has(r[0] + r[1]) && seen.add(r[0] + r[1])).sort((a, b) => a[0].localeCompare(b[0]));
        body = `<h2>${esc(letter)} <small>${fmt(list.length)}</small></h2><ul class="code-hits act-hits">${list.map(r => hitRow(r)).join('')}</ul>`;
      } else {
        const seen = new Set(), top = named.filter(r => r[3] !== 't' && !r[7] && !seen.has(r[1]) && seen.add(r[1])).slice(0, 60);
        body = `<h2>Acts whose sections the courts cite most</h2><ul class="code-hits act-hits">${top.map(r => hitRow(r)).join('')}</ul>`;
      }
      const letters = [...new Set(named.map(r => r[0][0].toUpperCase()).filter(ch => /[A-Z]/.test(ch)))].sort();
      app.innerHTML = `<div class="fade-in">${head('<span>Acts of Congress</span>', 'Acts of Congress by name',
        `Find a federal law by the name people use for it: its short title (“Religious Freedom Restoration Act of 1993”), a popular name (“Obamacare”, “Title IX”, “Section 1983”) or its initials (“RFRA”), or by its public law number (Pub. L. 92-318). Each act's page shows where it sits in the U.S. Code, the law as enacted, the laws that amended it, the regulations issued under it and the decisions and articles that cite it. ${fmt(new Set(named.map(r => r[0])).size)} names.`)}
        <section class="section">
          <form class="code-search" data-acts-search><input type="search" name="q" class="input" value="${esc(q)}" placeholder="An act's name, initials or public law number" aria-label="Find an act"><button class="btn btn-primary">Find</button></form>
          <div class="suggest" data-keep-scroll style="margin:12px 0">${letters.map(ch => `<a class="chip ${letter === ch ? 'on' : ''}" href="#/acts?l=${ch}">${ch}</a>`).join('')}</div>
          <p class="muted-line"><a class="link-arrow" href="#/acts/states">State acts by name</a></p>
          ${body}
          <p class="attrib">Names: the short-title notes in the United States Code (Office of the Law Revision Counsel, release point ${esc(FX.F.rp || '')}; public domain), the same office's Popular Name Tool, the titled parts of named acts as the Code's source credits print them, and a short hand-kept list of popular names with their sources (data/acts/aliases.json). Initials are made from short titles and marked as such.</p>
        </section></div>`;
      const f = app.querySelector('[data-acts-search]');
      f.addEventListener('submit', e => {
        e.preventDefault();
        const v = f.q.value.trim(), go = citeHref(v);
        location.hash = go || '#/acts' + (v ? '?q=' + encodeURIComponent(v) : '');
      });
    }).catch(fail);
  }
  function hitRow(r, best) {
    const code = /^code:/.test(r[1]);
    const href = code ? tkHref(r[5]) : actHref(r[1], r[2]);
    const what = code ? `${tkCite(r[5])}` : `${r[7] ? esc(r[7]) + ' · ' : ''}${r[6] ? `${fmt(r[6])} Code section${r[6] === 1 ? '' : 's'} · ` : ''}${esc(KINDS[r[3]] || '')}`;
    return `<li${best ? ' class="best"' : ''}><a href="${href}"><b>${esc(r[0])}</b> <span>${what}</span></a></li>`;
  }
  // a public law or Statutes at Large citation typed as a name: "Pub. L. 92-318", "Public Law 111-148", "P.L. 104-104"
  function citeHref(v) {
    const m = /^(?:pub(?:lic)?\.?\s*l(?:aw)?\.?|p\.?\s?l\.?)\s*(?:no\.?\s*)?(\d{2,3})\s*[-–‑]\s*(\d{1,4})$/i.exec(String(v || '').trim());
    return m ? actHref(`pl-${+m[1]}-${+m[2]}`) : null;
  }

  /* ------------------------------------------------------------ #/act/<id>[/<part>] */
  const TABS = [['overview', 'Overview'], ['sections', 'Code sections'], ['table', 'Every section'], ['amendments', 'Amendments'], ['regs', 'Regulations'], ['cases', 'Decisions'], ['articles', 'Articles'], ['terms', 'Defined terms'], ['related', 'Related acts']];
  function viewAct(seg, params) {
    const app = C.app, id = decodeURIComponent(seg[1] || ''), slug = seg.slice(2).map(decodeURIComponent).join('/');
    const tab = params.get('tab') || 'overview', here = location.hash;
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    law(id).then(rec => {
      if (location.hash !== here) return;
      if (!rec) return fromTable(id, tab, here);
      const P = slug ? (rec.p || {})[slug] : null;
      if (slug && !P) { location.replace(actHref(id)); return; }
      render(rec, slug, P, tab, params);
    }).catch(fail);
  }
  // a law the Code's own notes and credits no longer name: a page from its line in Table III
  function fromTable(id, tab, here) {
    return tableOf(id).then(T => T ? finder().catch(() => null).then(FX => [T, FX]) : []).then(([T, FX]) => {
      if (location.hash !== here) return;
      if (!T) return notFound(id);
      const rows = FX ? FX.rows.filter(r => r[1] === id) : [], own = rows.find(r => !r[2]);
      const pl = /^pl-(\d+)-/.exec(id);
      const rec = { id, l: T.l, d: T.d, s: T.s, c: pl ? +pl[1] : 0, mj: T.mj, t3: T.r.length, bare: true, nm: rows.map(r => [r[0], r[2], 'o', r[2] ? 'part' : 'act', '', '']) };
      if (own) rec.nm0 = own[0];
      render(rec, '', null, tab === 'overview' ? 'table' : tab, new URLSearchParams());
    });
  }
  function notFound(id) {
    const m = /^pl-(\d+)-(\d+)$/.exec(id);
    C.app.innerHTML = `<div class="fade-in prose"><div class="crumbs"><a href="#/code">Statutes</a><span>/</span><a href="#/acts">Acts of Congress</a></div><h1>${esc(m ? `Pub. L. ${m[1]}–${m[2]}` : id)}</h1>
      <p>The U.S. Code names no section as coming from this law: it may have been entirely temporary, private, an appropriation, or amended only provisions that are not in the Code. ${m && +m[1] >= 104 ? `<a href="${plUrl(id)}" target="_blank" rel="noopener">Read it at GovInfo ↗</a>` : ''}</p>
      <p><a class="btn btn-ghost" href="#/acts">Find an act by name</a></p></div>`;
  }
  function render(rec, slug, P, tab, params) {
    const app = C.app, id = rec.id, S = P || rec;
    const title = nameOf(rec, slug);
    document.title = `${title} · Lex Constitutio`;
    const names = (rec.nm || []).filter(n => n[1] === (slug || ''));
    const parts = Object.entries(rec.p || {}).filter(([s]) => !s.includes('/'));
    const counts = { sections: slug ? S.n : (rec.m || []).length + (rec.a || []).length + (rec.dv || []).length + (rec.n || []).length, amendments: (S.tl || []).length + (slug ? 0 : (rec.am || []).length), regs: S.cfrN || 0, cases: S.cc ? S.cc[0] + S.cc[1] : 0, articles: S.arN || 0, related: slug ? 0 : (rec.rfN || 0) + (rec.rbN || 0), terms: rec.dfN || 0, table: slug ? 0 : rec.t3 || 0 };
    const showN = t => t !== 'overview' && t !== 'cases' && counts[t];
    const mj = slug ? (rec.mjp || {})[slug] : rec.mj;
    const publine = [slug ? `${partLabel(slug)} of ${rec.l}` : rec.l, rec.s, rec.d && (rec.id === 'rs' ? 'enacted ' : 'approved ') + dateStr(rec.d), rec.c && `${ord(rec.c)} Congress`].filter(Boolean).map(esc).join(' · ');
    app.innerHTML = `<div class="fade-in"><div class="article act-page">
      <div>
        <div class="crumbs"><a href="#/code">Statutes</a><span>/</span><a href="#/acts">Acts of Congress</a>${slug ? `<span>/</span><a href="${actHref(id)}">${esc(nameOf(rec))}</a>` : ''}</div>
        <h1>${esc(title)}</h1>
        <div class="publine">${publine}</div>
        <div class="seg code-tabs" role="tablist">${TABS.map(([t, lab]) => (t === 'overview' && !rec.bare || counts[t]) ? `<a role="tab" aria-selected="${tab === t}" class="${tab === t ? 'on' : ''}" href="${actHref(id, slug, t)}">${lab}${showN(t) ? ` <small>${fmt(counts[t])}</small>` : ''}</a>` : '').join('')}</div>
        <div id="act-pane"></div>
      </div>
      <aside>
        <div class="panel"><h4>Details</h4><dl class="kv">
          ${/^pl-/.test(id) ? `<dt>Public law</dt><dd>${esc(rec.l)}${plUrl(id) ? ` <a href="${plUrl(id)}" target="_blank" rel="noopener" title="The law as enacted, at GovInfo">↗</a>` : ''}</dd>` : `<dt>Law</dt><dd>${esc(rec.l)}</dd>`}
          ${rec.s ? `<dt>Statutes at Large</dt><dd><a href="${statUrl(rec.s)}" target="_blank" rel="noopener">${esc(rec.s)} ↗</a></dd>` : ''}
          ${rec.d ? `<dt>${id === 'rs' ? 'Enacted' : 'Approved'}</dt><dd>${esc(dateStr(rec.d))}</dd>` : ''}
          ${rec.c ? `<dt>Congress</dt><dd>${ord(rec.c)}</dd>` : ''}
          ${S.rg && S.rg.length ? `<dt>In the Code</dt><dd>${fmt(rangeCount(S.rg))} section${rangeCount(S.rg) === 1 ? '' : 's'}</dd>` : ''}
          ${S.cc ? `<dt>Cited by</dt><dd>${S.cc[0] ? fmt(S.cc[0]) + ' Supreme Court' : ''}${S.cc[0] && S.cc[1] ? ', ' : ''}${S.cc[1] ? fmt(S.cc[1]) + ' circuit' : ''} citing references</dd>` : ''}
        </dl></div>
        ${mj ? `<div class="panel"><h4>Summary and history</h4><ul class="mini-list"><li><a class="t" href="#/statutes/${esc(mj)}">Major statutes page: summary, legislative history and Supreme Court cases</a></li></ul></div>` : ''}
        ${!slug && parts.length ? `<div class="panel"><h4>Parts of this act in the Code</h4><ul class="mini-list">${parts.map(([s, p]) => `<li><a class="t" href="${actHref(id, s)}">${esc(partLabel(s))}${(rec.nm || []).some(x => x[1] === s) ? ': ' + esc(nameOf(rec, s)) : ''}</a><div class="m">${fmt(p.n)} section${p.n === 1 ? '' : 's'}</div></li>`).join('')}</ul></div>` : ''}
        <div class="panel" id="act-doctrines" hidden></div>
        ${!slug && /^pl-/.test(id) ? '<div id="act-bills"></div>' : ''}
        ${slug ? `<div class="panel"><h4>The whole act</h4><ul class="mini-list"><li><a class="t" href="${actHref(id)}">${esc(nameOf(rec))}</a></li></ul></div>` : ''}
      </aside></div></div>`;
    const billsEl = document.getElementById('act-bills');   // bills related to this law that did not pass (app-failed-bills.js)
    if (billsEl && C.loadScriptOnce) C.loadScriptOnce('app-failed-bills.js').then(() => window.LexFailedBills && LexFailedBills.actPanel(billsEl, id)).catch(() => {});
    // doctrines whose landmark cases construe this law, through its Major statutes page
    if (mj && C.loadScriptOnce) C.loadScriptOnce('app-code.js').then(() => LexCode.mountDoctrines(document.getElementById('act-doctrines'), mj)).catch(() => {});
    const pane = document.getElementById('act-pane');
    ({ overview: paneOverview, sections: paneSections, table: paneTable, amendments: paneAmend, regs: paneRegs, cases: paneCases, articles: paneArticles, related: paneRelated, terms: paneTerms }[tab] || paneOverview)(pane, rec, slug, S, names, params);
  }

  function paneOverview(pane, rec, slug, S, names) {
    const id = rec.id;
    const kindNote = n => n[2] === 'r' ? `the name the Code's text uses (${n[4] || ''}${n[5] ? `, e.g. under ${tkCite(n[5])}` : ''})` : n[2] === 'a' ? 'initials of the short title (not an official name)' : n[2] === 's' ? (n[4] ? `short title, from the Code's note “${n[4]}”${n[5] ? ` under ${tkCite(n[5])}` : ''}` : 'short title') : n[2] === 'o' ? 'from the Law Revision Counsel’s Popular Name Tool' : n[2] === 'p' ? 'the act’s own title number with its short title' : (n[4] || 'popular name');
    // other names: hand-kept ones, then the act's own short titles; names of a part of the act (a subtitle or a section
    // with a short title of its own) are listed apart, and titled parts are in the side panel
    const own = nameOf(rec, slug);
    const scopeNames = slug ? [] : (rec.nm || []).filter(n => 'so'.includes(n[2]) && n[3] && n[3] !== 'act' && !n[1]);
    const KO = { c: 0, s: 1, o: 1.5, p: 2, r: 3, a: 4 };
    const nm = names.filter(n => n[0] !== own && !scopeNames.includes(n) && !(n[2] === 'p' && !slug)).sort((a, b) => KO[a[2]] - KO[b[2]]);
    const groups = [];
    for (const n of nm) { const g = groups.find(x => x.note === kindNote(n)); if (g) g.names.push(n[0]); else groups.push({ note: kindNote(n), names: [n[0]] }); }
    const added = slug ? [] : rec.a || [];
    const derived = rec.rgd || [];
    pane.innerHTML = `
      ${rec.pos && !slug ? `<p class="act-pos">This law enacted ${rec.pos.length > 1 ? 'Titles' : 'Title'} ${esc(rec.pos.join(', '))} of the U.S. Code as positive law: the title itself is the law, and the earlier acts it restated are named in each section's revision notes.</p>` : ''}
      ${groups.length ? `<h2>Also known as</h2><ul class="act-names">${groups.map(g => `<li><b>${g.names.map(esc).join(' · ')}</b> <span class="muted">${esc(g.note)}</span></li>`).join('')}</ul>` : ''}
      ${scopeNames.length ? `<p class="muted-line">Parts of this act also have short titles of their own: ${scopeNames.slice(0, 12).map(n => esc(n[0])).join('; ')}${scopeNames.length > 12 ? '; and more' : ''}.</p>` : ''}
      <h2>Where it is in the U.S. Code</h2>
      ${S.rg && S.rg.length ? `<p class="muted-line">Sections whose source credit begins with this ${slug ? 'part of the ' : ''}law: they are its own provisions, as now in force and amended (current through the Code's release point).</p><p class="act-rg">${rangeHtml(S.rg)}</p>` : ''}
      ${added.length ? `<h3>Sections it added to other acts <small>${fmt(added.length)}</small></h3><p class="muted-line">Provisions this law inserted into an existing act (“as added”): they are numbered as part of that act.</p><p class="act-rg">${rangeHtml(rec.rga)}</p>` : ''}
      ${derived.length ? `<h3>Restated in the Code from this law</h3><p class="muted-line">This law's provisions were reenacted in a positive-law title or in the Revised Statutes; the Law Revision Counsel's derivation notes trace these sections back to it.</p><p class="act-rg">${rangeHtml(derived)}</p>` : ''}
      ${!(S.rg && S.rg.length) && !added.length && !derived.length ? `<p class="muted-line">None of this law's provisions stands as a section of its own in the Code. ${(rec.am || []).length ? `It amended ${fmt(rec.am.length)} section${rec.am.length === 1 ? '' : 's'} (see Amendments).` : ''} ${(rec.n || []).length ? `${fmt(rec.n.length)} of its provisions are printed as notes under Code sections.` : ''}</p>` : ''}
      <h2>As enacted</h2>
      <p class="muted-line">The law as Congress passed it, before any later amendment. It differs from the current Code text, and it includes provisions the Code prints only as notes or not at all.</p>
      <ul class="mini-list act-links">
        ${rec.s ? `<li><a class="t" href="${statUrl(rec.s)}" target="_blank" rel="noopener">${esc(rec.s)}, Statutes at Large (GovInfo) ↗</a><div class="m">the official printing of the enacted law${/^pl-/.test(id) ? '' : '; the page is where the Code\u2019s citations of it begin'}</div></li>` : ''}
        ${plUrl(id) ? `<li><a class="t" href="${plUrl(id)}" target="_blank" rel="noopener">${esc(rec.l)}, slip law (GovInfo) ↗</a><div class="m">the enrolled text with its legislative history notes</div></li>` : ''}
        ${id === 'rs' ? '<li><a class="t" href="https://www.govinfo.gov/app/collection/statute" target="_blank" rel="noopener">Statutes at Large (GovInfo) ↗</a><div class="m">the Revised Statutes of 1874 are volume 18, part 1</div></li>' : ''}
      </ul>
      <div id="act-leg"></div>
      <section id="act-connected" hidden></section>
      ${(S.tl || []).length ? `<h2>Amended since <small>${fmt(S.tl.length)} laws</small></h2><p class="muted-line">The latest laws that changed this ${slug ? 'part' : 'act'}'s sections:</p><ul class="mini-list">${S.tl.slice(-5).reverse().map(x => `<li><a class="t" href="${actHref(x[0])}">${esc(lnName(rec, x[0]))}</a><div class="m">${esc(dateStr(x[1]))} · ${fmt(x[2])} section${x[2] === 1 ? '' : 's'}</div></li>`).join('')}</ul><a class="link-arrow" href="${actHref(id, slug, 'amendments')}">All amendments</a>` : ''}
      ${(S.cfr || []).length ? `<h2>Regulations</h2><ul class="mini-list">${S.cfr.slice(0, 5).map(r => cfrItem(r)).join('')}</ul><a class="link-arrow" href="${actHref(id, slug, 'regs')}">All ${fmt(S.cfrN)} CFR parts and recent rulemaking</a>` : ''}
      ${(S.top || []).length ? `<h2>Most cited sections</h2><ul class="mini-list">${S.top.slice(0, 6).map(([tk, sc, ca]) => `<li><a class="t" href="${tkHref(tk, 'citing')}">${esc(tkCite(tk))}</a><div class="m">${sc ? fmt(sc) + ' Supreme Court · ' : ''}${fmt(ca)} circuit</div></li>`).join('')}</ul><a class="link-arrow" href="${actHref(id, slug, 'cases')}">Leading decisions</a>` : ''}
      <p class="attrib">From the United States Code's source credits and notes (Office of the Law Revision Counsel; public domain): a section's credit names the law it comes from, the laws that added it and every law that amended it. Popular names that the Code does not print are hand-kept with their source. Statutes at Large and public laws: GovInfo (U.S. Government Publishing Office).</p>`;
    legHistory(document.getElementById('act-leg'), rec);
    if (C.mountConnected) C.mountConnected(document.getElementById('act-connected'), 'act', (rec.m || []).filter(x => !slug || x[1] === slug || String(x[1] || '').startsWith(slug + '/')).map(x => x[0]));
  }
  // the legislative history file of build_leg_history.py, where it was built for this law (the Code section pages use it too)
  function legHistory(el, rec) {
    const f = legFile(rec.id);
    if (!el || !f) return;
    script(`${base()}leg/${f}.js?${V()}`, () => (window.USC_LEG || {})[f.replace('_ch_', ' ch. ')] || (window.USC_LEG || {})[f]).then(L => {
      if (!el.isConnected || !L) return;
      const b = L.bill;
      el.innerHTML = `<h2>Legislative history</h2><dl class="kv act-leg">
        ${L.title ? `<dt>Title</dt><dd>${esc(L.title)}</dd>` : ''}
        ${b ? `<dt>Bill</dt><dd>${esc(b.cite || '')}${b.sponsor ? `, sponsored by ${esc(b.sponsor)}` : ''}${b.intro ? `, introduced ${esc(dateStr(b.intro))}` : ''}</dd>` : ''}
        ${(L.reports || []).length ? `<dt>Reports</dt><dd>${L.reports.slice(0, 8).map(r => esc(r[0])).join('; ')}</dd>` : ''}
        ${(L.cr || []).length ? `<dt>Congressional Record</dt><dd>${L.cr.slice(0, 6).map(r => esc(dateStr(r[0]) + (r[1] ? ': ' + r[1] : ''))).join('; ')}</dd>` : ''}
      </dl><p class="muted-line">From GovInfo's public law, Statutes at Large and bill status records.</p>`;
    }).catch(() => {});
  }
  const CFRT = ['', 'General Provisions', 'Federal Financial Assistance', 'The President', 'Accounts', 'Administrative Personnel', 'Domestic Security', 'Agriculture', 'Aliens and Nationality', 'Animals and Animal Products', 'Energy', 'Federal Elections', 'Banks and Banking', 'Business Credit and Assistance', 'Aeronautics and Space', 'Commerce and Foreign Trade', 'Commercial Practices', 'Commodity and Securities Exchanges', 'Conservation of Power and Water Resources', 'Customs Duties', "Employees' Benefits", 'Food and Drugs', 'Foreign Relations', 'Highways', 'Housing and Urban Development', 'Indians', 'Internal Revenue', 'Alcohol, Tobacco Products and Firearms', 'Judicial Administration', 'Labor', 'Mineral Resources', 'Money and Finance: Treasury', 'National Defense', 'Navigation and Navigable Waters', 'Education', 'Panama Canal [Reserved]', 'Parks, Forests, and Public Property', 'Patents, Trademarks, and Copyrights', "Pensions, Bonuses, and Veterans' Relief", 'Postal Service', 'Protection of Environment', 'Public Contracts and Property Management', 'Public Health', 'Public Lands: Interior', 'Emergency Management and Assistance', 'Public Welfare', 'Shipping', 'Telecommunication', 'Federal Acquisition Regulations System', 'Transportation', 'Wildlife and Fisheries'];
  const cfrItem = r => `<li><a class="t" href="#/code/cfr/${esc(r[0])}/${esc(r[1])}">${esc(r[0])} CFR Part ${esc(r[1])}${r[3] ? ': ' + esc(r[3]) : ''}</a><div class="m">${r[4] ? esc(r[4]) + ' · ' : ''}names ${fmt(r[2])} of these sections as authority <a href="https://www.ecfr.gov/current/title-${esc(r[0])}/part-${esc(r[1])}" target="_blank" rel="noopener" aria-label="Open in the eCFR">eCFR ↗</a></div></li>`;

  // Table III: every section of the law as passed, and where the Code put it
  const STATUS = { 'Rep.': 'Repealed', 'Elim.': 'Eliminated', 'Rev. T.': 'Title since revised', new: 'New section', 'nt new': 'New note' };
  const FIRST = 200;
  function paneTable(pane, rec) {
    pane.innerHTML = '<p class="muted-line" role="status"><span class="spinner sm"></span> Loading…</p>';
    tableOf(rec.id).then(T => {
      if (!pane.isConnected) return;
      if (!T) { pane.innerHTML = '<p class="muted-line">The table could not be loaded right now.</p>'; return; }
      const names = (rec.nm || []).filter(n => !n[1] && n[0] !== rec.nm0);
      const code = ([, , t, s]) => {
        if (!t) return '';
        // each section named is a link; "nt" is a note under the section, a range links to its first section
        const tt = t.toLowerCase();
        return `${esc(t)} U.S.C. ` + s.split(/,\s*/).map(x => {
          const m = /^(note prec\. |prec\. )?(\d[\w-]*?)( nt)?( prec\.?)?$/.exec(x);
          if (!m) return esc(x);
          const range = /^(\d+[a-z]*)-(\d+[a-z]*)$/.exec(m[2]), one = range && +range[2].replace(/\D/g, '') > +range[1].replace(/\D/g, '') ? range[1] : m[2];
          return `<a href="${tkHref(tt + '/' + one, m[3] ? 'history' : '')}">${esc(m[2])}</a>${m[3] ? ' (note)' : ''}`;
        }).join(', ');
      };
      const st = x => STATUS[x] || (/^R\.S\. Sec/.test(x) ? 'Restated as ' + x.replace('Sec', '§') : /^I\.R\.C\./.test(x) ? 'Replaced by the Internal Revenue Code of 1939' : x);
      const gone = r => /^(Rep|Elim|Rev|R\.S|I\.R\.C)/.test(r[4]);
      // where a section was repealed or its title rewritten, its number may now belong to another law: no link
      const row = r => `<tr><td>${r[0] ? '§ ' + esc(r[0]) : ''}</td><td>${gone(r) ? (r[2] ? `${esc(r[2])} U.S.C. ${esc(r[3].replace(/ nt\b/g, ' (note)'))}` : '') : code(r)}</td><td>${esc(st(r[4]))}</td></tr>`;
      const nGone = T.r.filter(gone).length;
      pane.innerHTML = `${rec.bare ? `${names.length ? `<p class="muted-line">Also known as ${names.slice(0, 8).map(n => esc(n[0])).join('; ')}.</p>` : ''}<p>No section of today’s U.S. Code names this law as its source.</p>` : ''}
        <h2>Every section, and where it went <small>${fmt(T.r.length)}</small></h2>
        <p class="muted-line">Each section of the law as passed, with the place in the U.S. Code it was assigned to. ${nGone ? `${fmt(nGone)} of these ${fmt(T.r.length)} entries ${nGone === 1 ? 'has' : 'have'} since been repealed, eliminated or restated elsewhere, so the number shown is the old one.` : ''}</p>
        <div class="usc-table-wrap" tabindex="0"><table class="usc-hist act-xwalk"><thead><tr><th>This law</th><th>U.S. Code</th><th>Since then</th></tr></thead><tbody>${T.r.slice(0, FIRST).map(row).join('')}</tbody></table></div>
        ${T.r.length > FIRST ? `<button type="button" class="btn btn-ghost" data-all>Show all ${fmt(T.r.length)}</button>` : ''}
        <p class="attrib">Table III and the classification tables of the United States Code (Office of the Law Revision Counsel; public domain). “Title since revised” means Congress later reenacted that whole title with new numbers.</p>`;
      const b = pane.querySelector('[data-all]');
      if (b) b.onclick = () => { pane.querySelector('tbody').insertAdjacentHTML('beforeend', T.r.slice(FIRST).map(row).join('')); b.remove(); };
    });
  }

  function paneSections(pane, rec, slug, S, names, params) {
    const H = rec.h || {};
    const st = x => x && /repealed|omitted|transferred|reserved|renumbered/.test(x) ? ` <span class="tag">${esc(x)}</span>` : '';
    const mem = (rec.m || []).filter(x => !slug || x[1] === slug || x[1].startsWith(slug + '/'));
    const groups = new Map();
    for (const x of mem) { const g = x[1] || ''; if (!groups.has(g)) groups.set(g, []); groups.get(g).push(x); }
    // sections whose earlier printed text is on the site (the Earlier versions tab of the section page)
    const HV = new Set([...(rec.hv || []), ...Object.values(rec.p || {}).flatMap(P => P.hv || [])]);
    const row = (sec, tk, extra) => `<tr><td>${sec ? '§ ' + esc(sec) : ''}</td><td><a href="${tkHref(tk)}">${esc(tkCite(tk))}</a>${H[tk] ? ' ' + esc(H[tk]) : ''}${HV.has(tk) ? ` <a class="tag" href="${tkHref(tk, 'versions')}" title="Earlier printed text of this section, and a compare view">earlier text</a>` : ''}${extra || ''}</td></tr>`;
    const dvNote = x => x[4] && x[4].length ? `<div class="m">${x[4].map(d => `${/^rs /.test(d[1]) ? 'R.S. § ' + esc(d[1].slice(3)) + ' from ' : 'from '}<a href="${actHref(d[0])}">${esc(lnName(rec, d[0]))}</a>${d[2] ? ' § ' + esc(d[2]) : ''}`).join('; ')}</div>` : '';
    pane.innerHTML = `${mem.length ? `<h2>The act's sections in the Code <small>${fmt(mem.length)}</small></h2>
      <p class="muted-line">Each section of ${slug ? 'this part of ' : ''}the law, by its own number in the act, and where the Code puts it. From the Code's source credits${rec.id === 'rs' ? ' (“R.S. §”)' : ''}.</p>
      ${[...groups].map(([g, xs]) => `${groups.size > 1 || g ? `<h3>${esc(partLabel(g) || 'Not in a titled part')}</h3>` : ''}<div class="usc-table-wrap" tabindex="0"><table class="usc-hist act-xwalk"><thead><tr><th>${rec.id === 'rs' ? 'R.S.' : 'Act'}</th><th>U.S. Code</th></tr></thead><tbody>${xs.map(x => row(x[2], x[0], st(x[3]) + dvNote(x))).join('')}</tbody></table></div>`).join('')}` : ''}
      ${!slug && (rec.a || []).length ? `<h2>Sections it added to other acts <small>${fmt(rec.a.length)}</small></h2><p class="muted-line">The provision of this law that added each section, and the act and section number it was added as.</p>
        <div class="usc-table-wrap" tabindex="0"><table class="usc-hist"><thead><tr><th>This law</th><th>Added as</th><th>U.S. Code</th></tr></thead><tbody>${rec.a.map(x => `<tr><td>${esc([partLabel(x[4]), x[5] && '§ ' + x[5]].filter(Boolean).join(', '))}</td><td><a href="${actHref(x[1])}">${esc(lnName(rec, x[1]))}</a>${x[3] ? ' § ' + esc(x[3]) : ''}</td><td><a href="${tkHref(x[0])}">${esc(tkCite(x[0]))}</a>${H[x[0]] ? ' ' + esc(H[x[0]]) : ''}</td></tr>`).join('')}</tbody></table></div>` : ''}
      ${!slug && (rec.dv || []).length ? `<h2>Sections restated from this law <small>${fmt(rec.dv.length)}</small></h2><p class="muted-line">From the derivation tables in the Code's revision notes and its Codification notes.</p><ul class="code-hits">${rec.dv.map(x => `<li><a href="${tkHref(x[0])}"><b>${esc(tkCite(x[0]))}</b> <span>${esc(H[x[0]] || '')}${x[3] ? ' · from § ' + esc(x[3]) : ''}${/^rs /.test(x[1]) ? ' · through R.S. § ' + esc(x[1].slice(3)) : ''}</span></a></li>`).join('')}</ul>` : ''}
      ${!slug && (rec.n || []).length ? `<h2>Provisions printed as notes <small>${fmt(rec.n.length)}</small></h2><p class="muted-line">Parts of this law that are in force but not classified as Code sections (findings, effective dates, rules of construction, temporary programs). The Code prints them as notes under these sections.</p><ul class="code-hits">${rec.n.map(x => `<li><a href="${tkHref(x[0], 'history')}"><b>${esc(tkCite(x[0]))} note</b> <span>${esc(x[3] || '')}${x[2] ? ' · § ' + esc(x[2]) : ''}</span></a></li>`).join('')}</ul>` : ''}
      <p class="attrib">Source credits, notes and headings: United States Code (Office of the Law Revision Counsel; public domain). A section can come from several laws; this page lists it under the law its credit names first.</p>`;
  }

  function paneAmend(pane, rec, slug, S) {
    const tl = (S.tl || []).slice().reverse();
    const am = slug ? [] : rec.am || [];
    const byTitle = new Map();
    for (const x of am) { const t = x[0].split('/')[0]; if (!byTitle.has(t)) byTitle.set(t, []); byTitle.get(t).push(x); }
    pane.innerHTML = `${tl.length ? `<h2>Laws that changed this ${slug ? 'part' : 'act'} <small>${fmt(tl.length)}</small></h2>
      <p class="muted-line">Every later law named in the source credits of these sections, newest first. A credit names a law each time it changed the section; the Amendments note under each section says what it changed.${(S.hv || []).length ? ` For ${fmt(S.hv.length)} of the sections the earlier text itself is on file (Earlier versions tab).` : ''}</p>
      <div class="usc-table-wrap" tabindex="0"><table class="usc-hist"><thead><tr><th>Date</th><th>Law</th><th>Sections changed</th></tr></thead><tbody>${tl.map(x => `<tr><td>${esc(dateStr(x[1]))}</td><td><a href="${actHref(x[0])}">${esc(lnName(rec, x[0]))}</a>${ln(rec, x[0]) && ln(rec, x[0])[0] ? ` <span class="muted">${esc(ln(rec, x[0])[1])}</span>` : ''}</td><td>${fmt(x[2])}</td></tr>`).join('')}</tbody></table></div>
      ${(S.hv || []).length ? `<p>Earlier text and compare: ${S.hv.slice(0, 20).map(tk => `<a href="${tkHref(tk, 'versions')}">${esc(tkCite(tk))}</a>`).join(', ')}${S.hv.length > 20 ? ', …' : ''}</p>` : ''}` : `<p class="muted-line">No later law is named in these sections' source credits.</p>`}
      ${am.length ? `<h2>Sections this law amended <small>${fmt(am.length)}</small></h2><p class="muted-line">The Code sections whose source credits name this law after the act they belong to, with the provision of this law that made the change.</p>
        ${[...byTitle].map(([t, xs]) => `<h3>Title ${esc(t.replace(/a$/, ' App.'))}</h3><ul class="code-hits">${xs.map(x => `<li><a href="${tkHref(x[0], 'history')}"><b>${esc(tkCite(x[0]))}</b> <span>${esc([partLabel(x[1]), x[2] && '§ ' + x[2]].filter(Boolean).join(', '))}${x[3] && x[3] !== 'amended' ? ' · ' + esc(x[3]) : ''}</span></a></li>`).join('')}</ul>`).join('')}` : ''}
      <p class="attrib">From the Code's source credits (Office of the Law Revision Counsel). Dates are the approval dates of the laws; an amendment can take effect later (see the section's Effective Date notes).</p>`;
  }

  function paneRegs(pane, rec, slug, S) {
    const rows = S.cfr || [];
    const byT = new Map();
    for (const r of rows) { if (!byT.has(r[0])) byT.set(r[0], []); byT.get(r[0]).push(r); }
    pane.innerHTML = `<h2>Regulations in the Code of Federal Regulations <small>${fmt(S.cfrN || rows.length)} parts</small></h2>
      <p class="muted-line">Binding regulations now in force that name one or more of these sections as their authority or as the statute they carry out, ranked by how many of the sections they name. From the Parallel Table of Authorities and Rules (Office of the Federal Register; agencies supply the citations, so a few are broad or out of date).</p>
      ${[...byT].map(([t, rs]) => `<h3>Title ${esc(t)} CFR <small>${esc(CFRT[+t] || '')}</small></h3><ul class="mini-list">${rs.map(cfrItem).join('')}</ul>`).join('')}
      ${rows.length < (S.cfrN || 0) ? `<p class="muted-line">Showing the ${rows.length} parts that name the most sections.</p>` : ''}
      <h2>Recent rulemaking in the Federal Register</h2>
      <p class="muted-line">Documents the Federal Register files under the leading parts above, newest first. A final rule is binding once it takes effect; a proposed rule is not binding; notices, including most guidance, interpretive statements and requests for comment, are not binding law.</p>
      <div id="act-fr"><p class="muted-line">Loading…</p></div>
      <p class="attrib">Federal Register documents: Federal Register API (Office of the Federal Register; public domain), read when this page opens.</p>`;
    mountFR(document.getElementById('act-fr'), rows.slice(0, 3));
  }
  const FR_TYPE = { Rule: ['Final rule', 'binding once effective'], 'Proposed Rule': ['Proposed rule', 'not binding'], Notice: ['Notice', 'not binding'], 'Presidential Document': ['Presidential document', ''] };
  function mountFR(el, parts) {
    if (!el) return;
    if (!parts.length) { el.innerHTML = '<p class="muted-line">No CFR part names these sections.</p>'; return; }
    const qs = parts.map(r => `conditions%5Bcfr%5D%5Btitle%5D=${encodeURIComponent(r[0])}&conditions%5Bcfr%5D%5Bpart%5D=${encodeURIComponent(r[1])}`);
    const get = q => fetch(`https://www.federalregister.gov/api/v1/documents.json?${q}&order=newest&per_page=8&fields%5B%5D=title&fields%5B%5D=type&fields%5B%5D=publication_date&fields%5B%5D=html_url&fields%5B%5D=agencies&fields%5B%5D=effective_on`).then(r => r.ok ? r.json() : { results: [] }).catch(() => ({ results: [] }));
    Promise.all(qs.map(get)).then(res => {
      if (!el.isConnected) return;
      el.innerHTML = res.map((J, i) => {
        const r = parts[i], docs = J.results || [];
        return `<h3>${esc(r[0])} CFR Part ${esc(r[1])}${r[3] ? ` <small>${esc(r[3])}</small>` : ''}</h3>${docs.length ? `<ul class="mini-list">${docs.map(d => { const ty = FR_TYPE[d.type] || [d.type, '']; return `<li><a class="t" href="${esc(d.html_url)}" target="_blank" rel="noopener">${esc(d.title)} ↗</a><div class="m"><span class="tag" title="${esc(ty[1])}">${esc(ty[0])}</span> ${esc(dateStr(d.publication_date))}${d.effective_on ? ' · effective ' + esc(dateStr(d.effective_on)) : ''}${(d.agencies || []).length ? ' · ' + esc(d.agencies.map(a => a.name).filter(Boolean).slice(0, 2).join(', ')) : ''}</div></li>`; }).join('')}</ul>` : '<p class="muted-line">No documents found.</p>'}`;
      }).join('') + `<p><a class="link-arrow" href="https://www.federalregister.gov/documents/search?${qs[0]}" target="_blank" rel="noopener">More at federalregister.gov ↗</a></p>`;
    });
  }

  // decisions: the citing lists of the most cited sections, merged by decision (usc/cites on the mirror, as on Code pages)
  const COURTS = { sc: 'Supreme Court', ca1: '1st Cir.', ca2: '2d Cir.', ca3: '3d Cir.', ca4: '4th Cir.', ca5: '5th Cir.', ca6: '6th Cir.', ca7: '7th Cir.', ca8: '8th Cir.', ca9: '9th Cir.', ca10: '10th Cir.', ca11: '11th Cir.', cadc: 'D.C. Cir.', cafc: 'Fed. Cir.' };
  const citeFile = k => String(k).split('/').map(x => encodeURIComponent(x.replace(/~/g, '~~').replace(/:/g, '~3A'))).join('/');
  const cites = tk => { const i = tk.indexOf('/'), t = tk.slice(0, i), k = tk.slice(i + 1); return script(`${base()}cites/${t}/${citeFile(k)}.js?cv=${window.USC_CV || ''}`, () => (window.USC_C || {})[tk]); };
  function paneCases(pane, rec, slug, S, names, params) {
    const top = (S.top || []).slice(0, 8), court = params.get('court') || '';
    pane.innerHTML = '<p class="muted-line">Loading citing decisions…</p>';
    Promise.all(top.map(x => cites(x[0]).then(D => [x[0], D]).catch(() => [x[0], null]))).then(L => {
      if (!pane.isConnected) return;
      const by = new Map();
      for (const [tk, D] of L) for (const r of (D && D.rows) || []) {
        const key = r[0] + '|' + r[1];
        const o = by.get(key) || { r, n: 0, secs: [] };
        o.n += r[5]; o.secs.push([tk, r[5]]); by.set(key, o);
      }
      let rows = [...by.values()].filter(o => !court || (court === 'sc' ? o.r[0] === 'sc' : o.r[0] !== 'sc'));
      rows.sort((a, b) => b.secs.length - a.secs.length || b.n - a.n || String(b.r[2]).localeCompare(String(a.r[2])));
      const H = c => actHref(rec.id, slug, 'cases') + (c ? '&court=' + c : '');
      const caseHref = r => r[0] === 'sc' ? `#/case/${r[1]}` : `#/circuit/${r[0]}/${(r[2] || '').slice(0, 4)}/${r[1]}`;
      pane.innerHTML = `<h2>Leading decisions</h2>
        <p class="muted-line">Supreme Court and federal appeals decisions on this site that cite the ${fmt(top.length)} most cited sections of this ${slug ? 'part' : 'act'}, those citing the most of them, then the most often, first. Each section's own Citing references tab has the full list.</p>
        <div class="seg" data-keep-scroll><a class="${!court ? 'on' : ''}" href="${H('')}">All</a><a class="${court === 'sc' ? 'on' : ''}" href="${H('sc')}">Supreme Court</a><a class="${court === 'ca' ? 'on' : ''}" href="${H('ca')}">Courts of appeals</a></div>
        <ul class="usc-cites">${rows.slice(0, 60).map(o => `<li><div><a href="${caseHref(o.r)}"><b>${esc(o.r[3] || 'Untitled')}</b></a> <span class="m">${esc(COURTS[o.r[0]] || o.r[0])}${o.r[2] ? ' · ' + esc(dateStr(o.r[2])) : ''}${o.r[4] ? ' · ' + esc(o.r[4]) : ''}</span>
          <div class="m2">Cites ${o.secs.map(([tk, n]) => `<a href="${tkHref(tk)}">${esc(tkCite(tk))}</a>${n > 1 ? ` (${n}×)` : ''}`).join(', ')}</div></div></li>`).join('') || '<li class="muted-line">No decision on this site cites these sections.</li>'}</ul>
        <p>${top.map(x => `<a class="tag" href="${tkHref(x[0], 'citing')}">${esc(tkCite(x[0]))}: ${fmt(x[1] + x[2])}</a>`).join(' ')}</p>
        <p class="attrib">Citing references: Supreme Court and federal courts of appeals opinions on this site, matched by citation (scripts/build_usc_cites.py).</p>`;
    }).catch(e => { pane.innerHTML = `<p class="muted-line">${esc(e.message)}</p>`; });
  }

  // the act's definitions, A-Z: the term, where it is defined and for what, and the start of the definition
  const SCOPE_W = { subchapter: 'this subchapter', chapter: 'this chapter', part: 'this part', subpart: 'this subpart', title: 'this title', act: 'this Act', section: 'its own section', subsection: 'its own subsection', division: 'this division', subtitle: 'this subtitle' };
  const defHref = d => tkHref(d[1]).replace(/(\?|$)/, d[2] ? '/' + d[2].split('/').map(encodeURIComponent).join('/') + '$1' : '$1');
  const defCite = d => tkCite(d[1]) + (d[2] ? d[2].split('/').map(x => `(${x})`).join('') : '');
  function paneTerms(pane, rec, slug) {
    pane.innerHTML = '<div class="loading" role="status"><div class="spinner"></div></div>';
    termsOf(rec.id).then(T => {
      if (!pane.isConnected) return;
      const mine = slug ? new Set((rec.m || []).filter(x => x[1] === slug || x[1].startsWith(slug + '/')).map(x => x[0])) : null;
      const D = ((T && T.df) || []).map((d, i) => [d, i]).filter(([d]) => !mine || mine.has(d[1]));
      if (!D.length) { pane.innerHTML = `<p class="muted-line">No definitions found in ${slug ? 'this part' : 'this act'}'s Code sections.</p>`; return; }
      const used = new Map();
      for (const [tk, L] of Object.entries((T && T.du) || {})) for (const i of L) used.set(i, (used.get(i) || 0) + 1);
      const letters = new Map();
      for (const x of D) { const L = (/[a-z]/i.exec(x[0][0]) ? x[0][0][0] : '#').toUpperCase(); if (!letters.has(L)) letters.set(L, []); letters.get(L).push(x); }
      pane.innerHTML = `<h2>Defined terms <small>${fmt(D.length)}</small></h2>
        <p class="muted-line">Words this ${slug ? 'part' : 'act'} defines in its Code sections, as the Code prints them now. A definition covers the unit its own words name (“for purposes of this subchapter”); check the section before relying on it elsewhere.</p>
        <p class="act-letters">${[...letters.keys()].map(L => `<a href="#" data-l="${esc(L)}">${esc(L)}</a>`).join(' ')}</p>
        ${[...letters].map(([L, xs]) => `<h3 id="act-t-${esc(L)}">${esc(L)}</h3><dl class="act-terms">${xs.map(([d, i]) => `<dt>${esc(d[0])}</dt><dd><a href="${defHref(d)}">${esc(defCite(d))}</a>${d[3] && SCOPE_W[d[3]] ? `, for ${SCOPE_W[d[3]]}` : ''}${used.get(i) ? ` · used in ${fmt(used.get(i))} other section${used.get(i) === 1 ? '' : 's'}` : ''}<div class="m">${esc(d[4])}</div></dd>`).join('')}</dl>`).join('')}
        <p class="muted-line">Found by the wording of the Code's text (“the term … means”), not by hand: a definition worded another way is missing.</p>`;
      pane.querySelectorAll && pane.querySelectorAll('.act-letters a').forEach(a => a.addEventListener('click', e => { e.preventDefault(); const h = document.getElementById('act-t-' + a.dataset.l); if (h) h.scrollIntoView({ block: 'start' }); }));
    });
  }
  // laws this act's sections name, and laws whose sections name this act (the Code's References in Text notes)
  function paneRelated(pane, rec) {
    const row = (law, slug2, n, tk) => `<tr><td><a href="${actHref(law, slug2 || '')}">${esc((slug2 ? partLabel(slug2) + ' of ' : '') + lnName(rec, law))}</a>${ln(rec, law) && ln(rec, law)[0] ? ` <span class="muted">${esc(ln(rec, law)[1])}</span>` : ''}</td><td>${fmt(n)}</td><td><a href="${tkHref(tk)}">${esc(tkCite(tk))}</a></td></tr>`;
    const table = (rows, more, head) => rows.length ? `<div class="usc-table-wrap" tabindex="0"><table class="usc-hist"><thead><tr><th>Law</th><th>${head}</th><th>For example</th></tr></thead><tbody>${rows.join('')}</tbody></table></div>${more > rows.length ? `<p class="muted-line">The ${fmt(rows.length)} named most often, of ${fmt(more)}.</p>` : ''}` : '<p class="muted-line">None.</p>';
    pane.innerHTML = `<h2>Laws this act names <small>${fmt(rec.rfN || 0)}</small></h2>
      <p class="muted-line">Other laws that this act's sections refer to by name.</p>
      ${table((rec.rf || []).map(x => row(x[0], x[1], x[2], x[3])), rec.rfN || 0, 'Sections naming it')}
      <h2>Laws that name this act <small>${fmt(rec.rbN || 0)}</small></h2>
      <p class="muted-line">Laws whose sections refer to this act by name: often laws that build on it, fund it or carve out from it.</p>
      ${table((rec.rb || []).map(x => row(x[0], '', x[1], x[2])), rec.rbN || 0, 'Sections naming this act')}
      <p class="muted-line">From the Code's References in Text notes, which identify each law a section's text names. A reference to a single section by number is in the section's own cross-references.</p>`;
  }
  function paneArticles(pane, rec, slug, S) {
    pane.innerHTML = '<p class="muted-line">Loading articles…</p>';
    C.ensureArticles(false).then(() => {
      const byId = new Map(C.articleList().map(a => [a.id, a]));
      const rows = (S.ar || []).filter(r => byId.has(r[0]));
      pane.innerHTML = `<h2>Law review articles <small>${fmt(S.arN || rows.length)}</small></h2>
        <p class="muted-line">Articles on this site whose free full text cites these sections, those citing them most often first.</p>
        <ul class="usc-cites">${rows.map(([id, n]) => { const a = byId.get(id); return `<li><div><a href="#/article/${encodeURIComponent(id)}"><b>${esc(a.t)}</b></a> <span class="m">${esc((a.a || []).slice(0, 3).join(', '))}${a.a && a.a.length ? ' · ' : ''}${esc(C.journalName(a.j) || '')}${a.y ? ' · ' + a.y : ''}</span><div class="m2">Cites these sections ${fmt(n)} time${n === 1 ? '' : 's'}</div></div></li>`; }).join('')}</ul>
        ${(S.arN || 0) > rows.length ? `<p class="muted-line">Showing the ${rows.length} that cite them most; each section's Law review articles tab lists the rest.</p>` : ''}
        <p class="attrib">Found by reading the free full texts of the articles on this site for citations of each section (scripts/article_statutes.py).</p>`;
    }).catch(e => { pane.innerHTML = `<p class="muted-line">${esc(e.message)}</p>`; });
  }

  /* ------------------------------------------------------------ on a Code section page */
  // "Part of" panel: the act a section comes from, its number in the act, the law that added it, the law it was restated from
  function mountSection(el, t, k, s, line) {
    if (!el || !s || !s.src) return;
    const tk = `${t}/${k}`, L = creditLaws(s.src);
    if (!L.base) return;
    Promise.all([law(L.base), L.added ? law(L.added) : null]).then(([B, A]) => {
      if (!el.isConnected || !B) return;
      const m = (B.m || []).find(x => x[0] === tk);
      const items = [];
      if (m) {
        const top = m[1] && m[1].split('/')[0], pn = top && (B.p || {})[top] ? nameOf(B, top) : '';
        items.push(`<li><a class="t" href="${actHref(B.id)}">${esc(nameOf(B))}</a><div class="m">${esc([m[2] && (B.id === 'rs' ? 'R.S. § ' : '§ ') + m[2], partLabel(m[1]), B.nm0 && /^(Pub\. L\.|Act of)/.test(B.l) && B.l].filter(Boolean).join(', '))}${pn ? ` · <a href="${actHref(B.id, top)}">${esc(pn)}</a>` : ''}</div></li>`);
        for (const d of m[4] || []) items.push(`<li><a class="t" href="${actHref(d[0])}">${esc(lnName(B, d[0]))}</a><div class="m">${/^rs /.test(d[1]) ? 'R.S. § ' + esc(d[1].slice(3)) + ' derived from it' : 'restated from it'}${d[2] ? ', § ' + esc(d[2]) : ''}</div></li>`);
      }
      if (A) {
        const a = (A.a || []).find(x => x[0] === tk);
        items.push(`<li><a class="t" href="${actHref(A.id)}">${esc(nameOf(A))}</a><div class="m">added this section${a ? ` (${esc([partLabel(a[4]), a[5] && '§ ' + a[5]].filter(Boolean).join(', '))})` : ''}</div></li>`);
      }
      // one line under the section's heading: the act it is part of, in the words a lawyer would cite it
      if (line && m && (B.nm0 || B.id === 'rs' || (B.pos || []).length)) {
        const top = m[1] && m[1].split('/')[0], partName = top && (B.p || {})[top] && (B.nm || []).some(x => x[1] === top) ? nameOf(B, top) : '';
        const own = /^Title [IVXLC]+ of the /.test(partName) ? partName : nameOf(B);
        line.innerHTML = `Part of <a href="${actHref(B.id, own === partName ? top : '')}">${esc(own)}</a>${m[2] ? `, ${B.id === 'rs' ? 'R.S. § ' : '§ '}${esc(m[2])}` : ''}${(m[4] || []).slice(0, 1).map(d => ` · ${/^rs /.test(d[1]) ? 'derived' : 'restated'} from <a href="${actHref(d[0])}">${esc(lnName(B, d[0]))}</a>${d[2] ? ', § ' + esc(d[2]) : ''}`).join('')}${A ? ` · added by <a href="${actHref(A.id)}">${esc(nameOf(A))}</a>` : ''}`;
        line.hidden = false;
      }
      if (!items.length) return;
      el.innerHTML = `<h4>Part of</h4><ul class="mini-list">${items.join('')}</ul>`;
      el.hidden = false;
      // terms this section uses that its act defines elsewhere
      if (B.dfN) termsOf(B.id).then(T => {
        const L = T && T.du && T.du[tk];
        if (!el.isConnected || !L || !L.length) return;
        el.insertAdjacentHTML ? el.insertAdjacentHTML('beforeend', termsList(T, L)) : (el.innerHTML += termsList(T, L));
      });
    }).catch(() => {});
  }
  /* the section's own text: words its act defines get a dotted underline, once a paragraph, with the definition on hover or tap */
  function termSpans(text, terms) {   // [[start, end, term index]] of whole words, longest term first, singular or plural
    if (!terms.length) return [];
    const pat = terms.slice().sort((a, b) => b[0].length - a[0].length).map(x => x[0].replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/ /g, '\\s+')).join('|');
    const rx = new RegExp('(?<![\\w-])(' + pat + ')(?:s|es)?(?![\\w-])', 'gi'), out = [], seen = new Set();
    const by = new Map(terms.map(x => [x[0].toLowerCase(), x[1]]));
    for (const m of text.matchAll(rx)) {
      const i = by.get(m[1].toLowerCase().replace(/\s+/g, ' '));
      // "State" and "Secretary" are defined words with a capital; "state of mind" is not one
      if (i == null || seen.has(i)) continue;
      const own = terms.find(x => x[1] === i)[0];
      if (/^[A-Z]/.test(own) && !/^[A-Z]/.test(m[1])) continue;
      seen.add(i); out.push([m.index, m.index + m[0].length, i]);
    }
    return out;
  }
  function markTerms(root, tk, src) {
    const L = root && src ? creditLaws(src) : {};
    if (!L.base) return;
    law(L.base).then(B => B && B.dfN && termsOf(B.id)).then(T => {
      if (!T || !root.isConnected) return;
      const here = tk.split('/').slice(0, 2).join('/'), scoped = { section: 1, subsection: 1, paragraph: 1 };
      const idx = new Set((T.du || {})[here] || []);
      T.df.forEach((d, i) => { if (d[1] === here && !(d[3] in scoped && d[3] !== 'section')) idx.add(i); });
      const terms = [...idx].map(i => [T.df[i] && T.df[i][0], i]).filter(x => x[0] && x[0].length > 2);
      if (!terms.length) return;
      let n = 0;
      root.querySelectorAll('.usc-b').forEach(p => {
        if (/\bterms?\s+[“"]/.test(p.textContent)) return;   // the definition itself
        const w = document.createTreeWalker(p, NodeFilter.SHOW_TEXT, { acceptNode: x => x.parentElement.closest('a, .gloss, .usc-num, h1, h2, h3, h4, b') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT });
        const nodes = [], seen = new Set();
        while (w.nextNode()) nodes.push(w.currentNode);
        for (const t of nodes) {
          const spans = termSpans(t.nodeValue, terms.filter(x => !seen.has(x[1])));
          if (!spans.length) continue;
          const f = document.createDocumentFragment();
          let last = 0;
          for (const [a, b, i] of spans) {
            seen.add(i); n++;
            f.append(t.nodeValue.slice(last, a));
            const el = document.createElement('span');
            el.className = 'gloss act-df'; el.dataset.d = i; el.tabIndex = 0; el.textContent = t.nodeValue.slice(a, b);
            f.append(el); last = b;
          }
          f.append(t.nodeValue.slice(last)); t.replaceWith(f);
        }
      });
      if (!n) return;
      const note = document.createElement('p');
      note.className = 'attrib act-df-note'; note.textContent = 'Words with a dotted underline are defined in the same act. Hover over or tap one for its definition.';
      root.querySelector('.usc-text').after(note);
      let tip = document.getElementById('gloss-tip'), t0;
      if (!tip) { tip = document.createElement('div'); tip.id = 'gloss-tip'; tip.className = 'gloss-tip'; tip.hidden = true; document.body.append(tip); }
      const show = el => {
        const d = T.df[+el.dataset.d];
        clearTimeout(t0);
        tip.innerHTML = `<b class="act-df-t">${esc(d[0])}</b><p>${esc(d[4])}</p><a href="${defHref(d)}">${esc(defCite(d))}</a><small>${d[3] && SCOPE_W[d[3]] ? 'Defined for ' + esc(SCOPE_W[d[3]]) : 'Defined in the same act'}</small>`;
        tip.hidden = false;
        const r = el.getBoundingClientRect();
        tip.style.left = Math.min(Math.max(10, r.left + scrollX), document.documentElement.clientWidth - tip.offsetWidth - 10) + 'px';
        tip.style.top = (r.bottom + scrollY + 6) + 'px';
      };
      const hide = () => { t0 = setTimeout(() => { tip.hidden = true; }, 200); };
      root.addEventListener('mouseover', e => { const x = e.target.closest('.act-df'); if (x) show(x); });
      root.addEventListener('mouseout', e => { if (e.target.closest('.act-df')) hide(); });
      root.addEventListener('focusin', e => { const x = e.target.closest('.act-df'); if (x) show(x); });
      root.addEventListener('focusout', e => { if (e.target.closest('.act-df')) hide(); });
      tip.onmouseenter = () => clearTimeout(t0);
      tip.onmouseleave = hide;
      window.addEventListener('hashchange', () => { tip.hidden = true; }, { once: true });
    }).catch(() => {});
  }
  const termsList = (T, L) => `<h4>Defined terms used here</h4><ul class="mini-list act-used">${L.slice(0, 15).map(i => T.df[i]).filter(Boolean).map(d => `<li><a class="t" href="${defHref(d)}">${esc(d[0])}</a><div class="m">${esc(defCite(d))}${d[3] && SCOPE_W[d[3]] ? ', for ' + SCOPE_W[d[3]] : ''}</div></li>`).join('')}</ul>${L.length > 15 ? `<p class="muted-line">and ${fmt(L.length - 15)} more</p>` : ''}`;
  // the Pub. L. citations in a source credit or note: each linked to its act page (internal) next to GovInfo's
  function linkLaws(html) {
    let depth = 0;
    return String(html || '').split(/(<[^>]+>)/).map(part => {
      if (part[0] === '<') { if (/^<a\b/i.test(part)) depth++; else if (/^<\/a>/i.test(part)) depth = Math.max(0, depth - 1); return part; }
      if (depth) return part;
      return part.replace(/Pub\.(\s|\u202f|\u00a0)*L\.(\s|\u202f|\u00a0)*(\d{1,3})[–‑-](\d{1,4})/g, (w, a, b, c, n) => `<a class="act-ref" href="${actHref(`pl-${c}-${n}`)}">${w}</a>`);
    }).join('');
  }
  // internal links in place of GovInfo's for the public laws a section's text and notes cite
  function relinkLaws(root) {
    if (!root) return;
    root.querySelectorAll('a[href*="govinfo.gov/link/plaw/"]').forEach(a => {
      const m = /link\/plaw\/(\d+)\/public\/(\d+)/.exec(a.getAttribute('href'));
      if (!m) return;
      a.setAttribute('href', actHref(`pl-${m[1]}-${m[2]}`));
      a.removeAttribute('target'); a.removeAttribute('rel');
      a.title = 'This law on Lex Constitutio: where it is in the Code, its text at GovInfo and its history';
    });
  }

  /* ------------------------------------------------------------ for the searches */
  // the best acts for a query, for app-code.js's Code search and app-search.js: [{name, href, meta, score, exact, kind}]
  function lookup(q, n) {
    const go = citeHref(q);
    return finder(q).then(FX => {
      const out = match(FX, q, n || 8).map(h => {
        const r = h.row, code = /^code:/.test(r[1]);
        return { name: r[0], href: code ? tkHref(r[5]) : actHref(r[1], r[2]), law: r[1], part: r[2], kind: r[3], score: h.score, exact: h.how === 'exact',
          meta: code ? tkCite(r[5]) : [r[7] && (r[3] === 'a' ? 'initials of ' : '') + r[7], !r[7] && KINDS[r[3]], r[6] ? `${fmt(r[6])} Code section${r[6] === 1 ? '' : 's'}` : ''].filter(Boolean).join(' · ') };
      });
      if (go) {
        // the law's own name, the most used of those the Code gives it: "Pub. L. 88-352 · Civil Rights Act of 1964"
        const id = go.split('/')[2], own = FX.rows.filter(r => r[1] === id && !r[2] && r[3] === 's').sort((a, b) => b[4] - a[4])[0];
        out.unshift({ name: own ? own[0] : `Pub. L. ${id.slice(3)}`, href: go, law: id, part: '', kind: 'pl', score: 200, exact: true, meta: own ? `Pub. L. ${id.slice(3)}` : 'Public law' });
      }
      return out;
    }).catch(() => (go ? [{ name: q.trim(), href: go, kind: 'pl', score: 200, exact: true, meta: 'Public law' }] : []));
  }

  /* ------------------------------------------------------------ state acts (scripts/build_state_acts.py) */
  // names that the state codes' own short-title sections give ("This Act may be cited as the Criminal Code of 2012"),
  // each with the unit of the code it covers. Loaded for the Acts finder's state list and for searches that name a state.
  const STATE_WORDS = { alabama: 'al', alaska: 'ak', arizona: 'az', arkansas: 'ar', california: 'ca', colorado: 'co', connecticut: 'ct', delaware: 'de',
    'district of columbia': 'dc', florida: 'fl', georgia: 'ga', hawaii: 'hi', idaho: 'id', illinois: 'il', indiana: 'in', iowa: 'ia', kansas: 'ks',
    kentucky: 'ky', louisiana: 'la', maine: 'me', maryland: 'md', massachusetts: 'ma', michigan: 'mi', minnesota: 'mn', mississippi: 'ms', missouri: 'mo',
    montana: 'mt', nebraska: 'ne', nevada: 'nv', 'new hampshire': 'nh', 'new jersey': 'nj', 'new mexico': 'nm', 'new york': 'ny', 'north carolina': 'nc',
    'north dakota': 'nd', ohio: 'oh', oklahoma: 'ok', oregon: 'or', pennsylvania: 'pa', 'rhode island': 'ri', 'south carolina': 'sc', 'south dakota': 'sd',
    tennessee: 'tn', texas: 'tx', utah: 'ut', vermont: 'vt', virginia: 'va', washington: 'wa', 'west virginia': 'wv', wisconsin: 'wi', wyoming: 'wy' };
  const STATE_NAME = Object.fromEntries(Object.entries(STATE_WORDS).map(([n, a]) => [a, n.replace(/\b\w/g, c => c.toUpperCase()).replace(' Of ', ' of ')]));
  // "Illinois Human Rights Act" -> ['il', 'human rights act'] (the longest state name first: "West Virginia" before "Virginia")
  function stateOf(q) {
    const nq = norm(q);
    for (const w of Object.keys(STATE_WORDS).sort((a, b) => b.length - a.length)) {
      const m = new RegExp(`(^| )${w}( |$)`).exec(nq);
      if (m) return [STATE_WORDS[w], (nq.slice(0, m.index) + ' ' + nq.slice(m.index + m[0].length)).trim()];
    }
    return null;
  }
  let SFX = null;
  const stateFinder = () => SFX ? Promise.resolve(SFX) : Promise.all([local('state-acts', () => window.USC_STATE_ACTS), local('states', () => window.USC_STATES).catch(() => ({}))])
    .then(([F, J]) => (SFX = { rows: F.rows, toks: F.rows.map(r => norm(r[0]).split(' ')), J }));
  // [name, state, key, short-title section, unit, outline path, first, last, count, kind]
  const stateHref = r => r[5] === '*' ? `#/code/${encodeURIComponent(r[2])}` : r[5] ? `#/code/${encodeURIComponent(r[2])}?open=${encodeURIComponent(r[5])}` : `#/code/${encodeURIComponent(r[2])}/${encodeURIComponent(r[3])}`;
  function stateMeta(SF, r) {
    const J = (SF.J || {})[r[1]] || {}, T = (J.titles || []).find(x => x.t === r[2]);
    return [STATE_NAME[r[1]] || r[1].toUpperCase(), T ? [J.short, T.num].filter(Boolean).join(' ') + (T.h ? ': ' + T.h : '') : J.short, r[5] === '*' ? `the whole code, ${fmt(r[8])} sections` : r[4] && r[4] !== 'section' ? `the ${r[4]}, ${fmt(r[8])} section${r[8] === 1 ? '' : 's'}` : 'one section'].filter(Boolean).join(' · ');
  }
  function lookupState(q, n) {
    const st = stateOf(q);
    if (!st) return Promise.resolve([]);
    return stateFinder().then(SF => {
      const [abbr, rest] = st, nq = norm(q), out = [];
      const qt = rest.split(' ').filter(w => w && !['of', 'the', 'act', 'and', 'state', 'code'].includes(w));
      SF.rows.forEach((r, i) => {
        if (r[1] !== abbr) return;
        const nn = norm(r[0]);
        let score = 0;
        if (nn === nq || nn === rest) score = 100;
        else if (qt.length && qt.every(w => SF.toks[i].some(t => t.startsWith(w)))) score = 40 + 30 * qt.length / Math.max(qt.length, SF.toks[i].filter(t => !['of', 'the', 'and', 'act'].includes(t)).length) + Math.min(10, r[8] / 20);
        if (score) out.push({ name: r[0], href: stateHref(r), state: r[1], score, exact: score >= 100, meta: stateMeta(SF, r) });
      });
      return out.sort((a, b) => b.score - a.score).slice(0, n || 8);
    }).catch(() => []);
  }
  // the named state acts a state code section sits in: its title key and outline path ('.0.3'), outermost first
  function stateActsAt(t, pidx) {
    return stateFinder().then(SF => SF.rows.filter(r => r[2] === t && (r[5] === '*' || (r[5] && (pidx === r[5] || String(pidx).startsWith(r[5] + '.')))))
      .sort((a, b) => (a[5] === '*' ? 0 : a[5].length) - (b[5] === '*' ? 0 : b[5].length)).map(r => ({ name: r[0], href: stateHref(r) })));
  }
  function viewStates(params) {
    const app = C.app, abbr = (params.get('st') || '').toLowerCase(), q = (params.get('q') || '').trim();
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    stateFinder().then(SF => {
      document.title = 'State acts by name · Lex Constitutio';
      const per = new Map();
      for (const r of SF.rows) per.set(r[1], (per.get(r[1]) || 0) + 1);
      const states = [...per.keys()].sort((a, b) => (STATE_NAME[a] || a).localeCompare(STATE_NAME[b] || b));
      let list = abbr ? SF.rows.filter(r => r[1] === abbr) : [];
      if (q) { const qt = norm(q).split(' ').filter(Boolean); list = (abbr ? list : SF.rows).filter(r => { const n = norm(r[0]); return qt.every(w => n.split(' ').some(t => t.startsWith(w))); }); }
      const body = abbr || q ? (list.length ? `<h2>${esc(abbr ? STATE_NAME[abbr] || abbr : 'All states')} <small>${fmt(list.length)}</small></h2><ul class="code-hits act-hits">${list.slice(0, 600).map(r => `<li><a href="${stateHref(r)}"><b>${esc(r[0])}</b> <span>${esc(stateMeta(SF, r))}</span></a>${r[10] ? ` <span class="m">Enacted by <a href="#/state-law/${esc(r[1])}/${encodeURIComponent(r[10])}">${esc(r[11] || r[10])}</a></span>` : ''}</li>`).join('')}</ul>${list.length > 600 ? '<p class="muted-line">The first 600; type a few words to narrow the list.</p>' : ''}` : '<p class="muted-line">No state act by that name here.</p>') : '<p class="muted-line">Pick a state, or type part of a name.</p>';
      app.innerHTML = `<div class="fade-in">${head('<a href="#/acts">Acts of Congress</a><span>/</span><span>State acts</span>', 'State acts by name',
        `The names that the state codes on this site give their own acts, chapters and articles in their short-title sections (“This Act may be cited as the Criminal Code of 2012”), with the part of the code each name covers. ${fmt(SF.rows.length)} names in ${fmt(states.length)} codes.`)}
        <section class="section">
          <form class="code-search" data-state-acts><select name="st" class="input" aria-label="State"><option value="">All states</option>${states.map(a => `<option value="${a}"${a === abbr ? ' selected' : ''}>${esc(STATE_NAME[a] || a)} (${fmt(per.get(a))})</option>`).join('')}</select><input type="search" name="q" class="input" value="${esc(q)}" placeholder="Part of an act's name" aria-label="Find a state act"><button class="btn btn-primary">Find</button></form>
          ${body}
          <p class="attrib">From each state code's own text (short-title and citation sections), as published by the state sources listed on the State codes page. Session laws and their numbers are not linked yet. California's codes give few short titles in their section headings, so few California names are here.</p>
        </section></div>`;
      const f = app.querySelector('[data-state-acts]');
      f.addEventListener('submit', e => { e.preventDefault(); const p = new URLSearchParams(); if (f.st.value) p.set('st', f.st.value); if (f.q.value.trim()) p.set('q', f.q.value.trim()); location.hash = '#/acts/states' + (p.toString() ? '?' + p : ''); });
      f.st.addEventListener('change', () => f.requestSubmit ? f.requestSubmit() : f.dispatchEvent(new Event('submit')));
    }).catch(fail);
  }

  function fail(e) {
    C.app.innerHTML = `<div class="ui-error-card"><h1>The act couldn’t load</h1><p>${esc((e && e.message) || 'Please try again.')}</p><div class="ui-error-actions"><button type="button" class="btn btn-primary" onclick="location.reload()">Try again</button><a class="btn btn-ghost" href="#/acts">Acts of Congress</a></div></div>`;
  }
  function view(seg, params) {
    if (seg[0] === 'acts' && seg[1] === 'states') return viewStates(params);
    return seg[0] === 'acts' || !seg[1] ? viewIndex(params) : viewAct(seg, params);
  }
  window.LexActs = { markTerms, view, lookup, lookupState, stateOf, stateActsAt, mountSection, linkLaws, relinkLaws, creditLaws, lawIdOf, match, norm, bucketOf, _test: { termSpans, fnv, partLabel, prepFind, citeHref } };
})();
