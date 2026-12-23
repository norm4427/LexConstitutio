/* Article writer (#/write, #/write/<draft id>). A word-processor page for a law review article or Note: click anywhere in the
   text to put a footnote there, and pull quotations and Bluebook citations from the research pane beside it. Every source a
   draft cites joins a research project made for that draft (My list › Projects, app-projects.js LexProjects.syncDraft).
   Built from the mockup Jack approved on Dec 21, 2026 (full editor, Tab indents, insertions land exactly at the cursor).

   The editor is the browser's own editing (contenteditable) with these rules on top:
     - a footnote is a marker <sup class="fn" data-id="f3"> in the text and a note below the page (st.fns[id].h, rich text);
       markers renumber as they move, deleting a marker takes its note out of the list (and Undo brings both back);
     - a citation is an atom <span class="wc" data-c="c7"> inside a note (st.cites[id] = {s, pin, sig, paren}); its text is
       drawn by app-writer-cite.js from the source record kept in the draft (st.src), so Id., supra and short case forms
       follow the order of the notes;
     - Tab indents (Shift+Tab outdents), lists nest, Ctrl+Alt+F inserts a footnote, Ctrl+Z right after an insertion takes it
       out again, the Google Docs shortcuts set styles, lists, alignment and indents;
     - pasted text comes in as plain text.
   Statutes, regulations, the Constitution, court of appeals decisions, books and web pages come from app-writer-sources.js.
   Research pane: the research assistant's index ranks cases and articles for the words typed (LexAsk._search, app-assistant.js),
   case names and U.S. Reports cites are matched in data/caseindex.js, article records come from data/art/<xx>.js, and a case's
   passages, with their U.S. Reports page, come from its opinion text (data/op/ or the opinions host, data/op-index.js).
   Storage: cl-drafts (the list) and cl-draft:<id> (one per draft), in this browser; drafts are in the research backup.
   Hooks: app.js routes #/write to LexWriter.view(app, seg, params). */
(function () {
  'use strict';
  if (window.LexWriter) return;
  const C = () => window.LexCore;
  const CITE = () => window.LexWriterCite;
  const SRC = () => window.LexWriterSources;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n).toLocaleString('en-US');
  const V = () => window.LC_VER || '';
  const IDX = 'cl-drafts', DK = 'cl-draft:';
  const fnv = id => { let h = 0x811c9dc5; for (let i = 0; i < id.length; i++) { h ^= id.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return (h % 256).toString(16).padStart(2, '0'); };

  (function css() {
    if (typeof document === 'undefined' || !document.head || document.getElementById('wr-css')) return;
    const l = document.createElement('link'); l.id = 'wr-css'; l.rel = 'stylesheet'; l.href = window.lcUrl(`styles-writer.css`);
    document.head.appendChild(l);
  })();

  /* ------------------------------------------------------------ storage */
  const readJSON = (k, f) => { try { const v = JSON.parse(localStorage.getItem(k)); return v == null ? f : v; } catch (e) { return f; } };
  function listDrafts() { const x = readJSON(IDX, null); return x && Array.isArray(x.d) ? x.d.filter(d => d && typeof d.id === 'string') : []; }
  function loadDraft(id) {
    const d = readJSON(DK + id, null);
    if (!d || d.v !== 1 || d.id !== id) return null;
    d.fns = d.fns && typeof d.fns === 'object' ? d.fns : {};
    d.cites = d.cites && typeof d.cites === 'object' ? d.cites : {};
    d.src = d.src && typeof d.src === 'object' ? d.src : {};
    return d;
  }
  function storeDraft(d) {
    d.up = Date.now();
    try {
      localStorage.setItem(DK + d.id, JSON.stringify(d));
      const list = listDrafts().filter(x => x.id !== d.id);
      list.unshift({ id: d.id, t: d.title, up: d.up, w: d.w || 0, f: d.f || 0 });
      localStorage.setItem(IDX, JSON.stringify({ v: 1, d: list }));
      return true;
    } catch (e) { return false; }
  }
  function removeDraft(id) {
    try {
      localStorage.removeItem(DK + id);
      if (window.LexWriterTools) window.LexWriterTools.dropVersions(id);
      localStorage.setItem(IDX, JSON.stringify({ v: 1, d: listDrafts().filter(x => x.id !== id) }));
    } catch (e) { /* storage blocked: nothing to remove */ }
  }
  function newDraft(title) {
    const d = { v: 1, id: 'd' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6), title: title || 'Untitled draft',
      html: '<p><br></p>', fns: {}, cites: {}, src: {}, n: 1, created: Date.now(), proj: '' };
    return storeDraft(d) ? d : null;
  }

  /* ------------------------------------------------------------ sanitizing stored or pasted HTML */
  // Only the editor's own markup survives: paragraphs, two heading levels, block quotes, lists, bold, italic, underline,
  // footnote markers and citation atoms, with an indent and an alignment. Anything else keeps its text and loses its tag.
  const BLOCK = new Set(['P', 'H2', 'H3', 'BLOCKQUOTE', 'UL', 'OL', 'LI']);
  const INLINE = new Set(['B', 'STRONG', 'I', 'EM', 'U', 'BR']);
  function clean(html, inNote) {
    const t = document.createElement('template');
    t.innerHTML = String(html || '');
    const walk = parent => {
      for (const n of [...parent.childNodes]) {
        if (n.nodeType === 3) continue;
        if (n.nodeType !== 1) { n.remove(); continue; }
        const tag = n.tagName;
        if (!inNote && tag === 'SUP' && n.classList.contains('fn') && /^f\w{1,20}$/.test(n.getAttribute('data-id') || '')) {
          const s = document.createElement('sup'); s.className = 'fn'; s.setAttribute('contenteditable', 'false');
          s.setAttribute('data-id', n.getAttribute('data-id')); s.textContent = n.textContent.replace(/\D/g, '') || '0';
          n.replaceWith(s); continue;
        }
        if (inNote && tag === 'SPAN' && n.classList.contains('wc') && /^c\w{1,20}$/.test(n.getAttribute('data-c') || '')) {
          const s = document.createElement('span'); s.className = 'wc'; s.setAttribute('contenteditable', 'false');
          s.setAttribute('data-c', n.getAttribute('data-c'));
          n.replaceWith(s); continue;
        }
        let keep = inNote ? INLINE.has(tag) : BLOCK.has(tag) || INLINE.has(tag) || tag === 'DIV';
        if (!keep || ['SCRIPT', 'STYLE', 'TEMPLATE', 'IFRAME', 'OBJECT'].includes(tag)) {
          if (['SCRIPT', 'STYLE', 'TEMPLATE', 'IFRAME', 'OBJECT'].includes(tag)) { n.remove(); continue; }
          walk(n);
          if (inNote && (tag === 'DIV' || tag === 'P') && n.previousSibling) n.before(document.createElement('br'));
          n.replaceWith(...n.childNodes);
          continue;
        }
        let el = n;
        if (tag === 'DIV') { el = document.createElement('p'); el.append(...n.childNodes); n.replaceWith(el); }
        const ml = parseFloat(n.style && n.style.marginLeft), ta = n.style && n.style.textAlign;
        for (const a of [...el.attributes]) el.removeAttribute(a.name);
        if (BLOCK.has(el.tagName)) {
          if (ml > 0 && ml <= 10) el.style.marginLeft = ml + 'em';
          if (['left', 'center', 'right', 'justify'].includes(ta)) el.style.textAlign = ta;
        }
        walk(el);
      }
    };
    walk(t.content);
    return t.innerHTML;
  }

  /* ------------------------------------------------------------ the drafts page */
  function viewList(app) {
    const ds = listDrafts().sort((a, b) => (b.up || 0) - (a.up || 0));
    const when = t => t ? new Date(t).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) : '';
    app.innerHTML = `<div class="wr-list-page">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/saved">My list</a></div>
        <h1>Article writer</h1>
        <p>Write a law review article or Note with a research pane beside the page. Click anywhere in the text to add a footnote, and pull quotations and Bluebook citations from Supreme Court opinions and law review articles. Every source you cite joins a research project for the draft. Drafts are kept in this browser and in the research backup.</p></div>
      <div class="wr-list-bar"><button class="btn btn-primary" id="wr-new">+ New draft</button><label class="btn btn-ghost wr-imp">Open a Word file<input type="file" id="wr-imp" accept=".docx" hidden></label><span class="wr-muted" id="wr-impn">Headings, lists, block quotes, italics and footnotes come along. The file stays on your device.</span></div>
      ${ds.length ? `<ul class="wr-drafts">${ds.map(d => `<li><a href="#/write/${esc(d.id)}"><b>${esc(d.t || 'Untitled draft')}</b>
          <small>${fmt(d.w || 0)} words · ${fmt(d.f || 0)} footnote${d.f === 1 ? '' : 's'} · edited ${esc(when(d.up))}</small></a>
          <button class="btn btn-ghost btn-sm" data-del="${esc(d.id)}" aria-label="Delete ${esc(d.t || 'Untitled draft')}">Delete</button></li>`).join('')}</ul>`
        : '<p class="wr-empty">No drafts yet. Start one, and it is saved in this browser as you type.</p>'}
    </div>`;
    app.querySelector('#wr-new').onclick = () => {
      const d = newDraft();
      if (!d) { alert('Could not start a draft: this browser’s storage is full or blocked.'); return; }
      location.hash = '#/write/' + d.id;
    };
    app.querySelector('#wr-imp').onchange = async e => {
      const f = e.target.files[0], note = app.querySelector('#wr-impn'); if (!f) return;
      note.textContent = 'Reading the file…';
      try {
        const r = await LexWriterTools.importFile(f), d = newDraft(r.title);
        if (!d) throw new Error('This browser’s storage is full or blocked.');
        Object.assign(d, { html: clean(r.html, false), fns: Object.fromEntries(Object.entries(r.fns).map(([k, v]) => [k, { h: clean(v.h, true) }])), n: r.n });
        if (!storeDraft(d)) { removeDraft(d.id); throw new Error('This browser’s storage is full or blocked.'); }
        location.hash = '#/write/' + d.id;
      } catch (err) { note.textContent = 'The file could not be opened. ' + err.message; e.target.value = ''; }
    };
    app.querySelectorAll('[data-del]').forEach(b => b.onclick = () => {
      const d = ds.find(x => x.id === b.dataset.del);
      if (!d || !confirm(`Delete “${d.t || 'Untitled draft'}”? Its research project stays in My list › Projects.`)) return;
      removeDraft(d.id); viewList(app);
    });
  }

  /* ------------------------------------------------------------ research data */
  const loadData = (n, g) => C().loadData(n, g);
  const script = src => C().loadScriptOnce(src);
  function caseIndex() {
    if (window.CASE_INDEX) return Promise.resolve(window.CASE_INDEX);
    return (window.LexSmart && LexSmart.ensureCases ? LexSmart.ensureCases() : loadData('caseindex', 'CASE_INDEX')).then(() => window.CASE_INDEX);
  }
  function caseRow(id) { return caseIndex().then(CI => (CI.n || []).find(r => r[0] === id) || null); }
  // a case's citation record: the Bluebook name, the U.S. Reports cite, and the docket and date for a slip opinion
  async function caseSource(r) {
    const x = { k: 'c', id: r[0], name: window.LexCite ? LexCite.caseName(r[1]) : r[1], full: r[1], cite: r[2] || '', year: r[3] || '' };
    x.short = CITE().caseShort(x.name);
    if (!x.cite) {
      const k = fnv(x.id);
      const S = await loadData('case/' + k, 'CASE_S_' + k).catch(() => null);
      const rec = S && S[x.id];
      if (rec) { x.docket = rec.d && rec.d !== 'None' ? rec.d : ''; x.date = rec.dec || ''; if (rec.cit) x.cite = rec.cit; }
    }
    return x;
  }
  function articleRecord(id) {
    const k = fnv(id);
    return loadData('art/' + k, 'ART_S_' + k).then(S => (S && S[id]) || null).catch(() => null);
  }
  // journal names in Bluebook form: the site's table for the main journals, else app-writer-cite.js (T13 words and spacing)
  function articleSource(a) {
    const J = CITE().journal(a.j, C().journalName(a.j), C().journalAbbr && C().journalAbbr(a.j), a.v);
    const x = { k: 'a', id: a.id, au: a.a || [], t: a.t || '', v: a.v || '', j: a.j || '', jn: J.jn, fp: a.fp || '', y: a.y || '' };
    if (J.warn) x.jwarn = 1;
    // a first page found later in OpenAlex (scripts/first_page_backfill.py) for an article whose record has none
    const F = window.FIRST_PAGES && FIRST_PAGES.fp;
    if (!x.fp && F && F[a.id]) { x.fp = F[a.id]; x.fpFrom = 'openalex'; }
    return x;
  }
  const firstPages = () => window.FIRST_PAGES ? Promise.resolve(window.FIRST_PAGES) : loadData('first-pages', 'FIRST_PAGES').catch(() => null);
  const srcKey = x => x.k + ':' + x.id;
  const srcHref = x => SRC().href(x);
  const OPENS = { c: 'case', a: 'article', s: 'section', r: 'regulation', u: 'clause', b: 'book', w: 'page' };

  /* the opinion text with U.S. Reports pages (the shape app-briefcheck.js reads): ops[].p[] = [text, [[pos, page]], ...] */
  function opinion(id) {
    return loadData('op-index', 'OPINION_INDEX').catch(() => null).then(ix => {
      ix = ix || {};
      const has = (ix.ids || []).includes(id), r2 = (ix.r2 || []).includes(id) && ix.base;
      if (!has && !r2) return null;
      if ((window.OPINIONS || {})[id]) return window.OPINIONS[id];
      return script((has ? 'data/op/' : ix.base) + id.replace('/', '_') + '.js').then(() => (window.OPINIONS || {})[id] || null).catch(() => null);
    });
  }
  /* The opinion with only the pages that go with the case's cite: the text may be paged by another reporter than the one cited
     (136 S. Ct. for 578 U.S.), or carry another reporter's numbers among its own. A copy: the reader's data stays as it is. */
  const cited = new Map();
  function fitPages(d, cite) {
    const m = /^\d+ (.+?) (\d+)$/.exec(cite || ''), own = /^\d+ (.+?) \d+$/.exec(d.cite || ''), other = !!(m && own && m[1] !== own[1]), a = m ? +m[2] : 0;
    const fits = x => !m || !/^\d+$/.test(x[1]) || (!other && +x[1] >= a && +x[1] <= a + 400);
    return Object.assign({}, d, { first: other ? null : d.first, ops: (d.ops || []).map(o => Object.assign({}, o, { p: (o.p || []).map(p => [p[0], (p[1] || []).filter(fits), ...p.slice(2)]) })) });
  }
  async function pagedOpinion(id) {
    if (cited.has(id)) return cited.get(id);
    const [d, r] = await Promise.all([opinion(id), caseRow(id).catch(() => null)]), x = d && fitPages(d, (r && r[2]) || d.cite);
    if (x) cited.set(id, x);
    return x || null;
  }
  /* a court of appeals or state decision: pages only from a text that marks where they turn, and none for a cite that has no pages */
  const PARA = /^\s*(?:[[{(]?\s*¶\s*(\d+)\s*\.?\s*[\]})]?|\{(\d+)\})\.?\s*/;
  async function lowerOpinion(x) {
    if (cited.has(x.id)) return cited.get(x.id);
    const st = SRC().isState(x), key = st ? `s/${x.id.split('/')[0]}/${x.id.split('/').pop()}` : 'c/' + x.id.split('/').pop();
    const d = await script(`https://opinions.lexconstitutio.com/${st ? 'state' : 'circuit'}/op/${x.id}.js`).then(() => (window.OPINIONS || {})[key]).catch(() => null);
    if (!d) return null;
    const f = fitPages(d, x.cite || d.cite);
    // "[¶ 28]", "{¶ 28}" or "¶28." opens each paragraph in many states: not the court's words to quote, but the pin of a public domain cite
    f.ops = f.ops.map(o => Object.assign({}, o, { p: o.p.map(p => {
      const m = PARA.exec(p[0] || ''), k = m && m[0].length;
      return m ? [p[0].slice(k), x.pd ? [[0, m[1] || m[2]]] : p[1].map(([at, n]) => [Math.max(0, at - k), n]), ...p.slice(2)] : x.pd ? [p[0], [], ...p.slice(2)] : p;
    }) }));
    // the first page holds until the next one is marked; when that mark is missing, the page isn't known yet
    const marks = x.cite && f.ops.some(o => o.p.some(p => p[1].length)), m1 = marks && f.ops.flatMap(o => o.p.flatMap(p => p[1]))[0];
    if (x.pd || !marks || +m1[1] !== +f.first + 1) f.first = null;
    if (!marks) f.ops = f.ops.map(o => Object.assign({}, o, { p: o.p.map(p => [p[0], [], ...p.slice(2)]) }));
    cited.set(x.id, f);
    return f;
  }
  // sentences with the page each starts on, and where the page turns inside it: {t, pg, turns: [[offset, page]], oi, a, k}
  const NOSPLIT = /(?:^|\s)(?:[A-Z]|U\.S|v|Inc|Co|Corp|No|Nos|e\.g|i\.e|Mr|Mrs|Ms|Dr|Ct|Cir|Cl|Art|Amdt|Stat|Supp|Ed|Ry|R\.R|Ass'n|Dept|Gov't|Jr|Sr|St|Id|id|ch|cl|pp|p|ff|App|Rev|Rep|Cong|Sess|Doc|Bd|Comm'n|Cf|cf|L|Ann|Ins|Nat'l|Int'l|U|N\.Y|D\.C|S\.Ct|F|Cranch|Wheat|Pet|How|Wall|Dall)\.$/;
  function sentences(d) {
    const out = [];
    let page = d.first != null ? Number(d.first) : null;
    (d.ops || []).forEach((o, oi) => {
      for (const p of o.p || []) {
        const txt = String(p[0] || ''), marks = (p[1] || []).map(m => [m[0], Number(m[1])]);
        const pageAt = pos => { let pg = page; for (const [at, n] of marks) if (at <= pos) pg = n; return pg; };
        let start = 0;
        const re = /[.?!][”"’)]*\s+(?=[“"(A-Z])/g;
        let m;
        const cut = end => {
          const raw = txt.slice(start, end), lead = raw.length - raw.trimStart().length, t = raw.trim();
          if (t.length >= 30) {
            const s0 = start + lead;
            out.push({ t, pg: pageAt(s0), turns: marks.filter(([at]) => at > s0 && at < s0 + t.length).map(([at, n]) => [at - s0, n]), oi, a: o.a, k: o.k });
          }
        };
        while ((m = re.exec(txt))) {
          const before = txt.slice(Math.max(0, m.index - 12), m.index + 1);
          if (NOSPLIT.test(before)) continue;
          cut(m.index + m[0].trimEnd().length);
          start = m.index + m[0].length;
        }
        cut(txt.length);
        for (const [, n] of marks) page = n;
      }
    });
    return out;
  }
  const STOP = new Set('the and of a an to in for on v vs by with is are was be that this it as or at from not'.split(' '));
  const qWords = q => String(q || '').toLowerCase().replace(/[“”"]/g, ' ').split(/[^a-z0-9§'-]+/).filter(w => w.length > 1 && !STOP.has(w));
  function passages(d, q, max) {
    const ws = qWords(q), phrase = String(q || '').toLowerCase().replace(/[“”"]/g, '').trim();
    if (!ws.length) return [];
    const seen = new Set(), once = s => { const k = s.t.toLowerCase().replace(/[^a-z0-9]/g, ''); return !seen.has(k) && seen.add(k); };      // some files hold an opinion twice
    return sentences(d).filter(once).map(s => {
      const lo = s.t.toLowerCase();
      let sc = 0;
      for (const w of ws) if (lo.includes(w)) sc += 1;
      if (sc && ws.length > 1 && lo.includes(phrase)) sc += ws.length;
      if (s.k === 'majority') sc += 0.3;
      return { s, sc };
    }).filter(x => x.sc >= Math.max(1, Math.ceil(ws.length / 2))).sort((a, b) => b.sc - a.sc || a.s.pg - b.s.pg).slice(0, max || 6).map(x => x.s);
  }
  // the pin for a piece of a sentence: "518" or "518-19" when a page turns inside it
  function pinFor(s, from, to) {
    let a = s.pg, b = s.pg;
    for (const [at, n] of s.turns) { if (at <= from) a = n; if (at < to) b = n; }
    if (a == null) return '';
    if (b == null || b === a) return String(a);
    const A = String(a), B = String(b);
    return A + '-' + (A.length === B.length && A.length > 2 && A.slice(0, -2) === B.slice(0, -2) ? B.slice(-2) : B);
  }

  /* ------------------------------------------------------------ the editor page */
  let live = null;   // the open editor, for tests and for leaving the page
  function viewDraft(app, id) {
    const d = loadDraft(id);
    if (!d) {
      app.innerHTML = `<div class="prose"><h1>Draft not found in this browser</h1><p>Drafts are kept in the browser they were written in. Restore a research backup to bring one over.</p><p><a class="btn btn-primary" href="#/write">All drafts</a></p></div>`;
      return;
    }
    const ui = `<div class="wr" id="wr">
      <div class="page-head wr-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/saved">My list</a><span>/</span><a href="#/write">Article writer</a></div>
        <div class="wr-bar">
          <label class="wr-tl"><span class="wr-lab">Draft · saved in this browser</span><input id="wr-title" value="${esc(d.title)}" aria-label="Title" maxlength="300"></label>
          <span class="wr-counts" id="wr-counts" aria-live="polite"></span>
          <div class="wr-views" role="group" aria-label="View" id="wr-views"><button type="button" data-v="write" aria-pressed="true">Write</button></div>
        </div></div>
      <div id="wr-write" data-view="write">
        <div class="wr-tools" role="toolbar" aria-label="Formatting">
          <select id="wr-style" aria-label="Paragraph style" title="Paragraph style (Ctrl+Alt+0, 1, 2)"><option value="p">Normal text</option><option value="h2">Part heading</option><option value="h3">Subheading</option><option value="blockquote">Block quote</option></select>
          <span class="wr-sep"></span>
          <button type="button" class="btn wr-tb" data-cmd="bold" aria-label="Bold" title="Bold (Ctrl+B)" style="font-weight:700">B</button>
          <button type="button" class="btn wr-tb" data-cmd="italic" aria-label="Italic" title="Italic (Ctrl+I)" style="font-style:italic">I</button>
          <button type="button" class="btn wr-tb" data-cmd="underline" aria-label="Underline" title="Underline (Ctrl+U)" style="text-decoration:underline">U</button>
          <span class="wr-sep"></span>
          <button type="button" class="btn wr-tb" data-cmd="justifyLeft" aria-label="Align left" title="Align left (Ctrl+Shift+L)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 10h10M4 14h16M4 18h10"/></svg></button>
          <button type="button" class="btn wr-tb" data-cmd="justifyCenter" aria-label="Center" title="Center (Ctrl+Shift+E)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M7 10h10M4 14h16M7 18h10"/></svg></button>
          <button type="button" class="btn wr-tb" data-cmd="justifyFull" aria-label="Justify" title="Justify (Ctrl+Shift+J)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 10h16M4 14h16M4 18h16"/></svg></button>
          <span class="wr-sep"></span>
          <button type="button" class="btn wr-tb" data-cmd="insertUnorderedList" aria-label="Bulleted list" title="Bulleted list (Ctrl+Shift+8)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1"/><circle cx="4.5" cy="12" r="1"/><circle cx="4.5" cy="18" r="1"/></svg></button>
          <button type="button" class="btn wr-tb" data-cmd="insertOrderedList" aria-label="Numbered list" title="Numbered list (Ctrl+Shift+7)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 6h10M10 12h10M10 18h10M4 5h1v4M4 9h2M4 15h2l-2 3h2"/></svg></button>
          <button type="button" class="btn wr-tb" data-cmd="outdent" aria-label="Decrease indent" title="Decrease indent (Ctrl+[ or Shift+Tab)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 6h9M11 12h9M11 18h9M7 9l-3 3 3 3"/></svg></button>
          <button type="button" class="btn wr-tb" data-cmd="indent" aria-label="Increase indent" title="Increase indent (Ctrl+] or Tab)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 6h9M11 12h9M11 18h9M4 9l3 3-3 3"/></svg></button>
          <span class="wr-sep"></span>
          <button type="button" class="btn btn-primary btn-sm" id="wr-addfn" title="Insert footnote (Ctrl+Alt+F)">Insert footnote</button>
          <button type="button" class="btn wr-tb" id="wr-undo" aria-label="Undo" title="Undo (Ctrl+Z)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 14 4 9l5-5"/><path d="M4 9h11a5 5 0 0 1 0 10h-3"/></svg></button>
          <button type="button" class="btn wr-tb" data-cmd="redo" aria-label="Redo" title="Redo (Ctrl+Y)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m15 14 5-5-5-5"/><path d="M20 9H9a5 5 0 0 0 0 10h3"/></svg></button>
          <span class="wr-hint">Tab indents · <kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>F</kbd> footnote</span>
        </div>
        <div class="wr-grid">
          <div class="wr-desk"><div class="wr-paper">
            <div id="wr-ed" class="wr-ed" contenteditable="true" spellcheck="true" aria-label="Article text" aria-multiline="true" role="textbox"></div>
            <div class="wr-rule" id="wr-rule" hidden></div>
            <ol id="wr-notes" class="wr-notes" aria-label="Footnotes"></ol>
          </div></div>
          <aside class="wr-pane" aria-label="Research">
            <div class="wr-tabs" role="tablist"><button type="button" class="wr-tab" role="tab" id="wr-tS" aria-selected="true">Research</button><button type="button" class="wr-tab" role="tab" id="wr-tP" aria-selected="false">Project</button></div>
            <div class="wr-where" id="wr-where"></div>
            <div id="wr-pS" class="wr-ps">
              <form class="wr-srch" role="search" id="wr-sf"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="wr-q" type="search" aria-label="Search cases, articles and laws" placeholder="Cases, articles, 42 U.S.C. § 1983" autocomplete="off"></form>
              <div class="wr-filters"><button type="button" class="wr-chip" data-f="all" aria-pressed="true">All</button><button type="button" class="wr-chip" data-f="c" aria-pressed="false">Cases</button><button type="button" class="wr-chip" data-f="a" aria-pressed="false">Articles</button><button type="button" class="wr-chip" data-f="l" aria-pressed="false">Laws and books</button><span id="wr-rc" aria-live="polite"></span></div>
              <details class="wr-add" id="wr-add"><summary>Add a source that isn’t on this site</summary><div id="wr-addf"></div></details>
            </div>
            <div class="wr-list" id="wr-res"></div>
            <div class="wr-list" id="wr-proj" hidden></div>
          </aside>
        </div>
      </div>
    </div>
    <div class="wr-pop" id="wr-pop" role="dialog" aria-label="Citation" hidden></div>`;
    app.innerHTML = ui;
    live = editor(app, d);
    for (const f of hooks) f(live);
  }
  const hooks = [];   // later steps add views (the cite check, the export) through LexWriter.extend

  function editor(app, d) {
    const $ = id => app.querySelector('#' + id);
    const ed = $('wr-ed'), notesEl = $('wr-notes'), titleEl = $('wr-title');
    const st = d;   // the draft is the state: html, fns, cites, src, n
    let order = [], citeOrder = [], saved = null, lastIns = null, filter = 'all', open = null, results = [], projTimer = 0, saveTimer = 0;
    const toast = m => { const t = document.getElementById('toast'); if (!t) return; t.textContent = m; t.classList.add('show'); clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove('show'), 3600); };
    const inner = s => s.replace(/“([^”]*)”/g, '‘$1’').replace(/"([^"]*)"/g, '‘$1’');
    // the quotation marks around a passage go, those inside it stay
    const unwrap = s => /^[“"][^“”"]*[”"]$/.test(s) ? s.slice(1, -1) : s.replace(/^[“"](?=[^“”"]*$)|(?<=^[^“”"]*)[”"]$/g, '');
    const onSave = [];
    const newId = p => p + (st.n++).toString(36);

    /* ---- footnotes and citations kept in step with the markers in the text */
    const noteEl = id => notesEl.querySelector(`li[data-n="${id}"]`);
    const noteText = id => noteEl(id)?.querySelector('.wr-ntext');
    function makeNote(id) {
      const li = document.createElement('li');
      li.className = 'wr-note'; li.dataset.n = id;
      li.innerHTML = `<button type="button" class="wr-num" data-back="${esc(id)}"></button><div class="wr-ntext" contenteditable="true" spellcheck="true" data-free="${esc(id)}"></div>`;
      li.querySelector('.wr-ntext').innerHTML = clean((st.fns[id] && st.fns[id].h) || '', true);
      return li;
    }
    function sync() {
      if (!ed.isConnected) return;
      const seen = new Set();
      order = [];
      ed.querySelectorAll('sup.fn').forEach(s => {
        const id = s.dataset.id;
        if (!st.fns[id] || seen.has(id)) { s.remove(); return; }
        seen.add(id); order.push(id);
        const n = String(order.length);
        if (s.textContent !== n) s.textContent = n;
      });
      // notes: keep the elements (and the caret in them), add new ones, take out those whose marker is gone, renumber
      [...notesEl.children].forEach(li => { if (!seen.has(li.dataset.n)) li.remove(); });
      let prev = null;
      order.forEach((id, k) => {
        let li = noteEl(id);
        if (!li) li = makeNote(id);
        if ((prev ? prev.nextSibling : notesEl.firstChild) !== li) { if (prev) prev.after(li); else notesEl.prepend(li); }
        const b = li.querySelector('.wr-num');
        if (b.textContent !== String(k + 1)) { b.textContent = k + 1; b.setAttribute('aria-label', `Footnote ${k + 1}: back to the text`); li.querySelector('.wr-ntext').setAttribute('aria-label', `Footnote ${k + 1}`); }
        prev = li;
      });
      $('wr-rule').hidden = !order.length;
      drawCites();
      counts();
      schedule();
    }
    // the case of a signal and of "Id." follows the text before the citation in its note
    function opensSentence(chip) {
      const box = chip.closest('.wr-ntext'), r = document.createRange();
      r.setStart(box, 0); r.setEndBefore(chip);
      const before = r.toString().replace(/\u200B/g, '').trim();
      return !before || /[.?!:][”’)]*$/.test(before);
    }
    const stopsAfter = ch => { let n = ch.nextSibling; while (n && n.nodeType === 3 && !n.data.replace(/\u200B/g, '')) n = n.nextSibling; return !!n && n.nodeType === 3 && /^\u200B*\.(?!\.)/.test(n.data); };
    function drawCites() {
      citeOrder = [];
      order.forEach((id, k) => {
        const box = noteText(id);
        if (!box) return;
        box.querySelectorAll('span.wc').forEach(ch => {
          const c = st.cites[ch.dataset.c];
          if (!c || !st.src[c.s]) { ch.remove(); return; }
          citeOrder.push(Object.assign({ id: ch.dataset.c, fn: k + 1, cap: opensSentence(ch), dot: stopsAfter(ch), el: ch }, c));
        });
      });
      const out = CITE().render(citeOrder, st.src);
      for (const c of citeOrder) {
        const o = out[c.id], h = CITE().html(o.runs);
        if (c.el.innerHTML !== h) c.el.innerHTML = h;
        c.el.classList.toggle('warn', !!o.warn.length);
        c.el.title = o.warn.includes('first-page') ? 'The site has no first page for this article. Add it before you export.' : 'Click to change the signal, pin page or parenthetical';
        c.el.setAttribute('role', 'button'); c.el.tabIndex = 0;
      }
    }
    // the words in the text and the notes, for the counter and the drafts list
    const words = s => (String(s).match(/[A-Za-z0-9’'§.-]+/g) || []).length;
    function bodyText() { const c = ed.cloneNode(true); c.querySelectorAll('sup.fn').forEach(s => s.remove()); return (c.textContent || '').replace(/\u200B/g, ' '); }
    function counts() {
      const b = words(bodyText()), n = words(notesEl.textContent || '');
      st.w = b; st.f = order.length;
      $('wr-counts').textContent = `${fmt(b)} words · ${fmt(b + n)} with footnotes · ${order.length} footnote${order.length === 1 ? '' : 's'}`;
    }
    function save() {
      st.html = ed.innerHTML; st.title = titleEl.value.trim() || 'Untitled draft';
      order.forEach(id => { const b = noteText(id); if (b) st.fns[id] = Object.assign(st.fns[id] || {}, { h: b.innerHTML }); });
      onSave.forEach(f => f());
      if (!storeDraft(st)) toast('Could not save: this browser’s storage is full or blocked. Download a copy before you close the page.');
    }
    function schedule() {
      if (!ed.isConnected) return;
      clearTimeout(saveTimer); saveTimer = setTimeout(save, 400);
      clearTimeout(projTimer); projTimer = setTimeout(syncProject, 1500);
      if (!$('wr-proj').hidden) drawProject();
    }

    /* ---- where the cursor was, so the pane inserts there */
    function where() {
      const s = getSelection();
      if (!s.rangeCount) return;
      const n = s.anchorNode;
      if (ed.contains(n)) saved = { at: 'body', r: s.getRangeAt(0).cloneRange() };
      else { const box = n && (n.nodeType === 1 ? n : n.parentNode).closest?.('.wr-ntext'); if (box && notesEl.contains(box)) saved = { at: 'note', id: box.dataset.free, r: s.getRangeAt(0).cloneRange() }; else return; }
      showWhere();
    }
    document.addEventListener('selectionchange', onSel);
    function onSel() { if (!ed.isConnected) { document.removeEventListener('selectionchange', onSel); return; } where(); toolState(); }
    function showWhere() {
      const w = $('wr-where');
      if (!saved || !saved.r.startContainer.isConnected) { w.textContent = 'Click in the text to choose where quotes and citations go. Until then they go at the end.'; return; }
      const box = saved.at === 'body' ? ed : noteText(saved.id);
      if (!box) { w.textContent = ''; return; }
      const r = document.createRange(); r.setStart(box, 0); r.setEnd(saved.r.startContainer, saved.r.startOffset);
      const before = r.toString().replace(/\u200B/g, '').replace(/\s+/g, ' ').trim().split(' ').slice(-6).join(' ');
      const num = saved.at === 'note' ? order.indexOf(saved.id) + 1 : 0;
      w.innerHTML = saved.at === 'note' ? `Citations go into footnote ${num}${before ? `, after <q>…${esc(before)}</q>` : ', at its start'}.`
        : before ? `Inserts at your cursor, after <q>…${esc(before)}</q>` : 'Inserts at the start of the text.';
    }
    // put the caret back where it was (or at the end of the text)
    function restore() {
      const s = getSelection();
      if (saved && saved.r.startContainer.isConnected) {
        (saved.at === 'body' ? ed : noteText(saved.id) || ed).focus({ preventScroll: true });
        s.removeAllRanges(); s.addRange(saved.r);
      } else {
        ed.focus({ preventScroll: true });
        const r = document.createRange(), last = [...ed.querySelectorAll('p,li,blockquote,h2,h3')].pop() || ed;
        r.selectNodeContents(last); r.collapse(false); s.removeAllRanges(); s.addRange(r);
        saved = { at: 'body', r: r.cloneRange() };
      }
      if (!s.isCollapsed) s.collapseToEnd();
      return saved.at;
    }
    function caretAfter(node) {
      const r = document.createRange(), n = node.nextSibling;
      if (n && n.nodeType === 3) r.setStart(n, n.data[0] === '\u200B' ? 1 : 0); else r.setStartAfter(node);
      r.collapse(true); const s = getSelection(); s.removeAllRanges(); s.addRange(r);
      saved = { at: ed.contains(node) ? 'body' : 'note', id: node.closest('.wr-ntext')?.dataset.free, r: r.cloneRange() };
      showWhere();
    }
    function chipFor(cid) { const s = document.createElement('span'); s.className = 'wc'; s.setAttribute('contenteditable', 'false'); s.dataset.c = cid; return s; }

    /* insert(o): o = {cite: {s, pin, sig, paren}, quote} adds a footnote at the cursor in the text (the quotation goes in the text
       before it), or, when the cursor is in a footnote, puts the citation (and quotation) there. Without o: an empty footnote. */
    function insert(o) {
      o = o || {};
      const at = restore();
      const r = getSelection().getRangeAt(0);
      const host = (r.startContainer.nodeType === 3 ? r.startContainer.parentNode : r.startContainer);
      const atom = host.closest && host.closest('sup.fn, span.wc');
      if (atom) { r.setStartAfter(atom); r.collapse(true); }
      const box = at === 'note' ? noteText(saved.id) : ed;
      const br = document.createRange(); br.setStart(box || ed, 0); br.setEnd(r.startContainer, r.startOffset);
      const before = br.toString().replace(/\u200B/g, '').slice(-2);
      const space = before && !/[\s\u200B(“‘]$/.test(before) ? ' ' : '';
      const frag = document.createDocumentFragment(), nodes = [];
      let cid = null;
      if (o.cite) { cid = newId('c'); st.cites[cid] = Object.assign({}, o.cite); }
      if (at === 'note' && cid) {
        const t = document.createTextNode(space + (o.quote ? '“' + inner(o.quote) + '” ' : '')); if (t.data) { frag.append(t); nodes.push(t); }
        const ch = chipFor(cid); frag.append(ch); nodes.push(ch);
        r.insertNode(frag);
        lastIns = { nodes, note: true };
        sync(); caretAfter(ch);
        toast(sourceToast(o.cite.s, cid));
        return;
      }
      const fid = newId('f');
      st.fns[fid] = { h: cid ? `<span class="wc" contenteditable="false" data-c="${cid}"></span>.` : '' };
      if (o.quote) { const t = document.createTextNode(space + '“' + inner(o.quote) + '”'); frag.append(t); nodes.push(t); }
      const sup = document.createElement('sup'); sup.className = 'fn'; sup.setAttribute('contenteditable', 'false'); sup.dataset.id = fid; sup.textContent = '0';
      frag.append(sup); nodes.push(sup);
      if (at === 'note') { ed.focus({ preventScroll: true }); restoreBodyEnd(); }
      const rr = getSelection().getRangeAt(0);
      rr.insertNode(frag);   // splits the text exactly at the cursor
      const n = sup.nextSibling;
      if (!n || n.nodeType !== 3 || !n.data.length) { const z = document.createTextNode('\u200B'); sup.after(z); nodes.push(z); }
      lastIns = { nodes, fid };
      sync();
      caretAfter(sup);
      ed.focus({ preventScroll: true });
      const num = order.indexOf(fid) + 1;
      if (!cid) { const f = noteText(fid); if (f) { f.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); f.focus(); } toast(`Footnote ${num} added. Type it below the text; Esc or the number takes you back.`); return; }
      toast(`Footnote ${num} added. ` + sourceToast(o.cite.s, cid));
    }
    function restoreBodyEnd() {
      const r = document.createRange(), last = [...ed.querySelectorAll('p,li,blockquote,h2,h3')].pop() || ed;
      r.selectNodeContents(last); r.collapse(false); const s = getSelection(); s.removeAllRanges(); s.addRange(r);
    }
    function sourceToast(s, cid) {
      const had = citeOrder.some(c => c.s === s && c.id !== cid);
      return had ? 'Ctrl+Z takes it out.' : 'The source joined this draft’s research project. Ctrl+Z takes it out.';
    }
    function undoIns() {
      if (!lastIns || !lastIns.nodes.every(n => n.isConnected)) { lastIns = null; return false; }
      const first = lastIns.nodes[0], prev = first.previousSibling, off = prev && prev.nodeType === 3 ? prev.data.length : -1;
      const box = first.parentNode;
      lastIns.nodes.forEach(n => n.remove()); lastIns = null;
      box.normalize(); sync();
      if (prev && prev.nodeType === 3 && prev.isConnected) { const r = document.createRange(); r.setStart(prev, Math.min(off, prev.data.length)); r.collapse(true); const s = getSelection(); s.removeAllRanges(); s.addRange(r); }
      toast('Taken out.');
      return true;
    }

    /* ---- blocks: indent as Word's Increase indent does; lists nest */
    const blockOf = () => { const s = getSelection(); if (!s.rangeCount) return null; let n = s.anchorNode; if (n && n.nodeType === 3) n = n.parentNode; return n && ed.contains(n) ? n.closest('li,p,h2,h3,blockquote') : null; };
    function indent(dir) {
      const b = blockOf(); if (!b) return;
      if (b.tagName === 'LI') { document.execCommand(dir > 0 ? 'indent' : 'outdent'); return; }
      const cur = parseFloat(b.style.marginLeft) || 0, nx = Math.max(0, Math.min(10, cur + dir * 2.5));
      b.style.marginLeft = nx ? nx + 'em' : ''; schedule();
    }
    function tabKey(shift) {
      const b = blockOf();
      if (b && b.tagName === 'LI') { document.execCommand(shift ? 'outdent' : 'indent'); return; }
      const s = getSelection();
      if (shift) {   // take out a tab just before the cursor, else outdent the paragraph
        const r = s.rangeCount && s.getRangeAt(0);
        if (r && r.collapsed && r.startContainer.nodeType === 3 && r.startContainer.data[r.startOffset - 1] === '\t') { s.modify('extend', 'backward', 'character'); document.execCommand('delete'); }
        else indent(-1);
        return;
      }
      document.execCommand('insertText', false, '\t');
    }
    const STYLES = { '0': 'p', '1': 'h2', '2': 'h3' };
    function setStyle(tag) { ed.focus({ preventScroll: true }); document.execCommand('formatBlock', false, tag); sync(); toolState(); }
    function toolState() {
      const b = blockOf(); if (!b) return;
      const t = b.tagName.toLowerCase(); $('wr-style').value = ['h2', 'h3', 'blockquote'].includes(t) ? t : 'p';
      app.querySelectorAll('.wr-tools [data-cmd]').forEach(x => { const c = x.dataset.cmd; if (/^(bold|italic|underline|justify|insert)/.test(c)) { let on = false; try { on = document.queryCommandState(c); } catch (e) { /* not supported */ } x.setAttribute('aria-pressed', on); } });
    }
    ed.addEventListener('keydown', e => {
      const k = e.key, mod = e.ctrlKey || e.metaKey;
      if (k === 'Tab') { e.preventDefault(); tabKey(e.shiftKey); return; }
      if (mod && e.altKey && (k === 'f' || k === 'F')) { e.preventDefault(); insert(); return; }
      if (mod && e.altKey && STYLES[k]) { e.preventDefault(); setStyle(STYLES[k]); return; }
      if (mod && e.shiftKey) {
        const m = { '&': 'insertOrderedList', '7': 'insertOrderedList', '*': 'insertUnorderedList', '8': 'insertUnorderedList', L: 'justifyLeft', E: 'justifyCenter', J: 'justifyFull' }[k.length === 1 ? k.toUpperCase() : k];
        if (m) { e.preventDefault(); document.execCommand(m); toolState(); return; }
      }
      if (mod && !e.shiftKey && (k === ']' || k === '[')) { e.preventDefault(); indent(k === ']' ? 1 : -1); return; }
      if (mod && !e.shiftKey && (k === 'z' || k === 'Z') && lastIns && !lastIns.note) { if (undoIns()) { e.preventDefault(); return; } }
      if (!['Control', 'Shift', 'Alt', 'Meta'].includes(k)) lastIns = null;
    });
    // pasted text comes in as text, paragraph by paragraph
    function pastePlain(e) {
      e.preventDefault();
      const t = (e.clipboardData || window.clipboardData).getData('text/plain').replace(/\r\n?/g, '\n');
      document.execCommand('insertText', false, t);
    }
    ed.addEventListener('paste', pastePlain);
    ed.addEventListener('click', e => {
      const s = e.target.closest('sup.fn'); if (!s) return;
      const n = noteEl(s.dataset.id); if (!n) return;
      n.scrollIntoView({ block: 'center', behavior: 'smooth' }); n.classList.add('flash'); setTimeout(() => n.classList.remove('flash'), 1400);
      const f = n.querySelector('.wr-ntext'); if (f) { f.focus({ preventScroll: true }); const r = document.createRange(); r.selectNodeContents(f); r.collapse(false); const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r); }
    });
    new MutationObserver(() => { clearTimeout(sync.m); sync.m = setTimeout(sync, 60); }).observe(ed, { childList: true, subtree: true, characterData: true });

    /* ---- the notes */
    const backTo = id => { const s = ed.querySelector(`sup.fn[data-id="${id}"]`); if (!s) return; s.scrollIntoView({ block: 'center', behavior: 'smooth' }); s.classList.add('flash'); setTimeout(() => s.classList.remove('flash'), 1400); caretAfter(s); ed.focus({ preventScroll: true }); };
    notesEl.addEventListener('input', e => {
      const box = e.target.closest('.wr-ntext'); if (!box) return;
      st.fns[box.dataset.free] = Object.assign(st.fns[box.dataset.free] || {}, { h: box.innerHTML });
      clearTimeout(drawCites.t); drawCites.t = setTimeout(() => { drawCites(); counts(); }, 250);
      lastIns = null;
      schedule();
    });
    notesEl.addEventListener('paste', e => { if (e.target.closest('.wr-ntext')) pastePlain(e); });
    notesEl.addEventListener('keydown', e => {
      const box = e.target.closest && e.target.closest('.wr-ntext');
      if (e.target.classList && e.target.classList.contains('wc') && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); citePop(e.target); return; }
      if (!box) return;
      const mod = e.ctrlKey || e.metaKey;
      if (e.key === 'Tab' && !e.shiftKey) { e.preventDefault(); document.execCommand('insertText', false, '\t'); return; }
      if (e.key === 'Escape') { e.preventDefault(); backTo(box.dataset.free); return; }
      if (mod && !e.shiftKey && (e.key === 'z' || e.key === 'Z') && lastIns && lastIns.note) { if (undoIns()) { e.preventDefault(); return; } }
      if (!['Control', 'Shift', 'Alt', 'Meta'].includes(e.key)) lastIns = null;
    });
    notesEl.addEventListener('click', e => {
      const b = e.target.closest('[data-back]'); if (b) { backTo(b.dataset.back); return; }
      const ch = e.target.closest('span.wc'); if (ch) citePop(ch);
    });

    /* ---- a citation's own settings: signal, pin page, parenthetical, short name */
    const pop = $('wr-pop');
    function citePop(ch) {
      const c = st.cites[ch.dataset.c], x = c && st.src[c.s];
      if (!x) return;
      const pinName = SRC().KINDS[x.k] ? SRC().KINDS[x.k].pin : 'Pin page';
      pop.innerHTML = `<form>
        <div class="wr-pop-h">${esc(x.k === 'c' ? x.name : SRC().title(x))}</div>
        <label>Signal<select name="sig">${CITE().SIGNALS.map(v => `<option value="${esc(v)}"${(c.sig || '') === v ? ' selected' : ''}>${esc(v || 'No signal')}</option>`).join('')}</select></label>
        ${pinName ? `<label>${pinName}<input name="pin" value="${esc(c.pin || '')}" placeholder="${{ c: 'e.g. 518 or 560-61', a: 'e.g. 1902', s: 'e.g. (a)(1)', r: 'e.g. (b)(2)' }[x.k] || 'e.g. 112'}" autocomplete="off"></label>` : ''}
        <label>Parenthetical<input name="paren" value="${esc(c.paren || '')}" placeholder="(Roberts, C.J., dissenting)" autocomplete="off"></label>
        ${SRC().KINDS[x.k] ? SRC().fields(x.k, x) : ''}${x.k === 'c' ? `<label>Case name<input name="nm" value="${esc(x.name || '')}" autocomplete="off"></label><label>Short name<input name="short" value="${esc(x.short || '')}" autocomplete="off"><small>Used in later citations: “${esc(x.short || '')}, ${esc(x.cite ? x.cite.replace(/ \d+$/, '') + ' at …' : 'slip op. at …')}”</small></label>` : ''}
        ${x.k === 'a' ? `<label>First page<input name="fp" value="${esc(x.fp || '')}" inputmode="numeric" autocomplete="off"><small>${x.fp ? 'From the site’s record.' : 'The site’s record has none. Add it from the article’s first page.'}</small></label>` : ''}
        <div class="wr-pop-b"><button class="btn btn-primary btn-sm">Done</button>${srcHref(x) ? `<a class="btn btn-ghost btn-sm" href="${esc(srcHref(x))}" target="_blank" rel="noopener">Open ${x.st ? 'section' : OPENS[x.k]}</a>` : ''}<button type="button" class="btn btn-ghost btn-sm" data-rm>Remove</button></div></form>`;
      pop.hidden = false;
      const rr = ch.getBoundingClientRect(), w = Math.min(340, innerWidth - 16);
      pop.style.width = w + 'px';
      pop.style.left = Math.max(8, Math.min(rr.left, innerWidth - w - 8)) + scrollX + 'px';
      pop.style.top = rr.bottom + 6 + scrollY + 'px';
      const f = pop.querySelector('form');
      const apply = () => {
        const v = Object.fromEntries(new FormData(f).entries());
        c.sig = v.sig || ''; if (v.pin != null) c.pin = String(v.pin).trim(); c.paren = String(v.paren || '').trim();
        if (c.paren && !/^\(.*\)$/.test(c.paren)) c.paren = '(' + c.paren.replace(/^\(|\)$/g, '') + ')';
        if (x.k === 'c' && v.short != null && v.short.trim()) x.short = v.short.trim();
        if (x.k === 'c' && v.nm != null && v.nm.trim()) x.name = v.nm.trim();
        if (SRC().KINDS[x.k]) {   // the record itself; its id stays, so every footnote that cites it follows
          const r = SRC().read(x.k, v);
          if (!r.err) { const id = x.id, seen = x.seen; if (x.k !== 's' || !('nm' in r.x)) delete x.nm; if (x.k === 's') for (const f of ['tt', 'st', 'cl', 'vol', 'at', 'y', 'rl']) delete x[f]; Object.assign(x, r.x, { id }, seen ? { seen } : {}); }
        }
        if (x.k === 'a' && v.fp != null) x.fp = /^\d{1,5}$/.test(v.fp.trim()) ? +v.fp.trim() : x.fp;
        drawCites(); schedule();
      };
      f.addEventListener('input', apply);
      f.onsubmit = e => { e.preventDefault(); apply(); closePop(); ch.focus({ preventScroll: true }); };
      pop.querySelector('[data-rm]').onclick = () => { const box = ch.closest('.wr-ntext'); ch.remove(); delete st.cites[ch.dataset.c]; if (box) st.fns[box.dataset.free].h = box.innerHTML; closePop(); sync(); };
      pop.querySelector('select').focus();
    }
    function closePop() { pop.hidden = true; pop.innerHTML = ''; }
    document.addEventListener('mousedown', outside, true);
    function outside(e) { if (!pop.isConnected) { document.removeEventListener('mousedown', outside, true); return; } if (!pop.hidden && !pop.contains(e.target) && !e.target.closest('span.wc')) closePop(); }
    pop.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); closePop(); } });

    /* ---- toolbar */
    $('wr-addfn').addEventListener('mousedown', e => e.preventDefault());
    $('wr-addfn').addEventListener('click', () => insert());
    app.querySelectorAll('.wr-tools [data-cmd]').forEach(b => {
      b.addEventListener('mousedown', e => e.preventDefault());
      b.addEventListener('click', () => { ed.focus({ preventScroll: true }); const c = b.dataset.cmd; if (c === 'indent' || c === 'outdent') indent(c === 'indent' ? 1 : -1); else document.execCommand(c); lastIns = null; sync(); toolState(); });
    });
    $('wr-undo').addEventListener('mousedown', e => e.preventDefault());
    $('wr-undo').addEventListener('click', () => { if (!undoIns()) { ed.focus({ preventScroll: true }); document.execCommand('undo'); } sync(); });
    $('wr-style').addEventListener('change', e => setStyle(e.target.value));
    $('wr-title').addEventListener('input', () => schedule());

    /* ---- research pane */
    const res = $('wr-res');
    const citedNums = () => { const m = {}; citeOrder.forEach(c => { (m[c.s] = m[c.s] || new Set()).add(c.fn); }); return m; };
    let searchTok = 0, defs = null;   // defs: definitions of the word searched for (app-defined.js)
    async function search(q) {
      q = q.trim();
      const tok = ++searchTok;
      defs = deep = null; exact = false;
      if (q.length < 2) { results = []; drawResults(q); return; }
      const defP = script('app-defined.js').then(() => window.LexDefined.quotes(q, 4)).catch(() => null);
      $('wr-rc').textContent = 'Searching…';
      const out = [], seen = new Set();
      const add = x => { const k = x.row ? 'c:' + x.row[0] : x.src ? srcKey(x.src.x) : 'a:' + x.art.id; if (!seen.has(k)) { seen.add(k); out.push(x); } };
      try {
        const more = SRC().find(q).catch(() => []);   // statutes, regulations, clauses, circuit decisions, library books
        if (/\d/.test(q)) await SRC().ready();      // the parser of state codes
        if (tok !== searchTok) return;
        const typed = SRC().typed(q);
        if (typed) (await more).forEach(m => add({ src: m }));
        const CI = await caseIndex();
        if (tok !== searchTok) return;
        // a U.S. Reports cite, or a case name
        const cm = /^(\d{1,3})\s*U\.?\s?S\.?\s*(\d{1,4})$/i.exec(q);
        const ws = qWords(q).filter(w => w !== 'v');
        const rows = CI.n || [];
        if (cm) rows.filter(r => r[2] === `${cm[1]} U.S. ${cm[2]}`).forEach(r => add({ row: r }));
        else if (ws.length && !typed) {
          const named = rows.filter(r => { const n = r[1].toLowerCase(); return ws.every(w => n.includes(w)); }).sort((a, b) => (b[5] || 0) - (a[5] || 0)).slice(0, 5);
          named.forEach(r => add({ row: r, named: true }));
        }
        if (tok !== searchTok) return;
        const extra = typed ? [] : await more;
        extra.filter(m => m.top).forEach(m => add({ src: m }));
        if (tok !== searchTok) return;
        // a cite that names one decision needs no results by topic
        const plain = s => String(s || '').toLowerCase().replace(/[^a-z0-9]/g, '');
        exact = !!(cm && out.length) || extra.some(m => m.top && m.x.cite && plain(m.x.cite) === plain(q));
        if (!typed && !exact && window.LexAsk && LexAsk._search) {
          const R = await LexAsk._search(q);
          if (tok !== searchTok) return;
          const hits = (R.res || []).filter(r => r.d.k === 'c' || r.d.k === 'a').slice(0, 24);
          const texts = LexAsk._texts ? await LexAsk._texts(hits.map(r => r.pid)).catch(() => ({})) : {};
          if (tok !== searchTok) return;
          const arts = await Promise.all(hits.map(r => r.d.k === 'a' ? articleRecord(r.d.r[0]) : null));
          if (arts.some(a => a && !a.fp)) await firstPages();
          hits.forEach((r, i) => {
            if (r.d.k === 'c') { const row = r.c || rows.find(x => x[0] === r.d.r[0]); if (row) add({ row, sum: texts[r.pid], lab: window.RS_META ? RS_META.labels[RS_META.L[r.pid]] : '' }); }
            else if (arts[i]) add({ art: arts[i] });
          });
        }
        extra.forEach(m => add({ src: m }));
      } catch (e) {
        if (tok === searchTok) { $('wr-rc').textContent = ''; res.innerHTML = `<p class="wr-muted">The search could not load (${esc(e.message)}). Check the connection and try again.</p>`; }
        return;
      }
      results = out.map(r => r.row ? { x: { k: 'c', id: r.row[0], name: window.LexCite ? LexCite.caseName(r.row[1]) : r.row[1], full: r.row[1], cite: r.row[2] || '', year: r.row[3] || '' }, row: r.row, sum: r.sum, lab: r.lab }
        : r.src ? r.src : { x: articleSource(r.art), art: r.art });
      results.forEach(r => { if (r.x.k === 'c' && !r.x.short) r.x.short = CITE().caseShort(r.x.name); });
      const df = await defP;
      if (tok === searchTok) { defs = df; drawResults(q); }
    }
    const shown = () => results.filter(r => filter === 'all' || (filter === 'l' ? !/^[ac]$/.test(r.x.k) : r.x.k === filter));
    function drawResults(q) {
      const list = shown(), cited = citedNums();
      $('wr-rc').textContent = q && q.length > 1 ? `${list.length} result${list.length === 1 ? '' : 's'}` : '';
      if (!q || q.length < 2) {
        deep = null;
        res.innerHTML = `<p class="wr-muted">Search by topic (“state standing”), by case name, or by citation: 549 U.S. 497, 804 F.3d 277, 661 S.W.2d 497, 42 U.S.C. § 1983, Cal. Penal Code § 187, Fed. R. Civ. P. 12(b)(6), 29 C.F.R. § 1910.1, art. I, § 8, the Fourth Amendment, or Tex. Const. art. I, § 23. Name a state to search its constitution: “Texas constitution bear arms”.</p>`;
        return;
      }
      const D = defs && filter !== 'a' && filter !== 'l' ? `<article class="wr-card"><div class="wr-kind"><span>How courts define “${esc(defs.w)}”</span></div>
        ${defs.rows.map((d, i) => `<div class="wr-pas"><p>${esc(d.text)}</p><div class="wr-pasm"><span><a href="#/${d.court ? 'circuit' : 'case'}/${esc(d.id)}?tab=opinion${d.page ? '&pg=' + d.page : ''}" target="_blank" rel="noopener"><i>${esc(d.name)}</i></a>, ${esc(d.cite)}${d.page ? ', ' + d.page : ''} (${esc([d.court, d.year].filter(Boolean).join(' '))})</span><button type="button" class="btn btn-ghost btn-sm" data-df="${i}" title="Select part of the passage first to quote only that part">Insert quote</button></div></div>`).join('')}
        <div class="wr-acts"><a class="btn btn-ghost btn-sm" href="${esc(C().hashFor('defined', { w: defs.w }))}" target="_blank" rel="noopener">All its definitions</a></div></article>` : '';
      const cards = list.map((r, i) => {
        const x = r.x, k = srcKey(x), isO = open === k, nums = cited[k] ? [...cited[k]] : null;
        const meta = x.k === 'c' ? [x.cite || (x.ct ? x.docket : 'No U.S. Reports cite yet'), x.year].filter(Boolean).join(' · ')
          : x.k !== 'a' ? (x.k === 'b' ? [CITE().authorList(x.au), x.y].filter(Boolean).join(' · ') : r.meta || '') : [CITE().authorList(x.au), [x.v, x.jn, x.fp].filter(Boolean).join(' '), x.y].filter(Boolean).join(' · ');
        let body = '';
        if (isO) {
          if (!/^[ac]$/.test(x.k)) body = r.text && r.text.length ? `<div class="wr-pas-box" data-text="${esc(k)}">${partsOf(r).map(j => [r.text[j], j]).map(([t, j]) => `<div class="wr-pas" data-j="${j}"><p>${esc(t)}</p><div class="wr-pasm"><span>${esc(SRC().title(x) + ((r.pins || [])[j] || ''))}${r.pins && r.pins[j] === null ? ' · add the subsection yourself' : ''}</span><button type="button" class="btn btn-ghost btn-sm" data-qx="${j}" title="Select part of the text first to quote only that part">Insert quote</button></div></div>`).join('')}${r.pins && r.text.length > SHOWN ? `<form class="wr-osrch" data-in="${esc(k)}"><input type="search" aria-label="Search this section" placeholder="Search this section’s ${r.text.length} parts" value="${esc(r.tq || '')}"><button class="btn btn-ghost btn-sm">Search</button></form>` : ''}</div>`
            : x.k === 'b' ? '<p class="wr-muted">The citation leaves out the edition. Click it in the footnote to add the edition you used and its page.</p>' : '<p class="wr-muted">Click the citation in the footnote to add a subsection.</p>';
          else if (x.k === 'c') body = (r.sum ? `<p class="wr-info"><b>${esc(r.lab || 'Summary')}</b>${esc(r.sum.length > 700 ? r.sum.slice(0, 699) + '…' : r.sum)}</p>` : '')
            + `<div class="wr-pas-box" data-pas="${esc(x.id)}"><p class="wr-muted">Looking for passages in the opinion…</p></div>`;
          else body = (r.art.ab ? `<p class="wr-info"><b>${r.art.abx ? 'Summary' : 'Abstract'}</b>${esc(r.art.ab.length > 900 ? r.art.ab.slice(0, 899) + '…' : r.art.ab)}</p>` : '')
            + (!x.fp ? '<p class="wr-wbox">The site’s record has no first page for this article, so its footnote leaves a blank to fill in before you export.</p>'
              : x.fpFrom ? '<p class="wr-muted">The first page comes from OpenAlex, not the journal: the Check view lists it so you can confirm it against the article.</p>' : '')
            + (r.art.pdf ? `<p class="wr-muted">To quote the article itself, <a href="#/pdf?u=${encodeURIComponent(r.art.pdf)}&t=${encodeURIComponent(x.t)}" target="_blank" rel="noopener">open its PDF</a>: select a passage there and choose Copy quote, which keeps the page.</p>` : '');
        }
        return `<article class="wr-card" data-i="${i}"><div class="wr-kind"><span>${esc(SRC().kindName(x))}${(x.k === 'c' || x.k === 'a' || x.k === 'b') && (x.year || x.y) ? ' · ' + esc(x.year || x.y) : ''}</span>${nums ? `<span class="wr-badge">Cited · ${nums.length > 1 ? 'nn.' : 'n.'} ${nums.join(', ')}</span>` : ''}</div>
          <button type="button" class="wr-rt" data-open="${esc(k)}" aria-expanded="${isO}">${esc(x.k === 'c' && r.row ? r.row[1] : SRC().title(x))}</button>
          ${meta ? `<div class="wr-meta">${esc(meta)}</div>` : ''}${r.note ? `<p class="wr-wbox">${esc(r.note)}</p>` : ''}${r.snip && !isO ? `<p class="wr-snip">${r.snip}</p>` : ''}${body}
          <div class="wr-acts"><button type="button" class="btn btn-primary btn-sm" data-c="${i}">Insert citation</button><a class="btn btn-ghost btn-sm" href="${esc(srcHref(x))}" target="_blank" rel="noopener">Open ${x.st ? 'section' : OPENS[x.k]}</a></div></article>`;
      }), n0 = list.filter(r => !r.deep).length;
      res.innerHTML = D + (n0 ? cards.slice(0, n0).join('') : list.length ? '' : `<p class="wr-muted">Nothing matches “${esc(q)}”${filter !== 'all' ? ' in ' + { c: 'cases', a: 'articles', l: 'laws and books' }[filter] : ''}. Try fewer words, a case name or a cite.</p>`)
        + (filter === 'a' || filter === 'l' || exact || SRC().typed(q) ? '' : deepBox(cards.slice(n0)));
      const box = res.querySelector('[data-pas]');
      if (box) drawPassages(box, box.dataset.pas, $('wr-q').value);
    }
    /* The parts of a section to show, as places in r.text: those with the words searched for in it, else the subsection the cite names
       and what is under it, else its first parts. */
    const SHOWN = 8;
    function partsOf(r) {
      const all = r.text.map((t, j) => j);
      if (!r.pins) return all;
      const ws = String(r.tq || '').toLowerCase().split(/\s+/).filter(Boolean);
      if (ws.length) return all.filter(j => ws.every(w => ((r.pins[j] || '') + ' ' + r.text[j]).toLowerCase().includes(w))).slice(0, 12);
      const under = r.pin ? all.filter(j => (r.pins[j] || '').startsWith(r.pin)) : [];
      return (under.length ? under : all).slice(0, SHOWN);
    }
    res.addEventListener('submit', e => {
      const k = e.target.dataset.in, r = k && results.find(r => srcKey(r.x) === k); if (!r) return;
      e.preventDefault(); r.tq = e.target.querySelector('input').value.trim(); drawResults($('wr-q').value.trim());
      const i = res.querySelector('[data-in] input'); if (i) i.focus({ preventScroll: true });
    });
    /* decisions of the courts below, found by what their opinions say; read only when asked for: {q, where, busy, more, err} */
    let deep = null, exact = false, deepWhere = 'circuit';
    const STATES = 'Alabama,Alaska,Arizona,Arkansas,California,Colorado,Connecticut,Delaware,District of Columbia,Florida,Georgia,Hawaii,Idaho,Illinois,Indiana,Iowa,Kansas,Kentucky,Louisiana,Maine,Maryland,Massachusetts,Michigan,Minnesota,Mississippi,Missouri,Montana,Nebraska,Nevada,New Hampshire,New Jersey,New Mexico,New York,North Carolina,North Dakota,Ohio,Oklahoma,Oregon,Pennsylvania,Rhode Island,South Carolina,South Dakota,Tennessee,Texas,Utah,Vermont,Virginia,Washington,West Virginia,Wisconsin,Wyoming'.split(',');
    const deepBox = cards => `<section class="wr-deep"><h3>Search inside other courts’ opinions</h3>
      <form class="wr-osrch"><select id="wr-dw" aria-label="Courts">${[['circuit', 'Federal courts of appeals'], ['state', 'State courts'], ...STATES.map(s => [s, s])].map(([v, t]) => `<option value="${v}"${v === deepWhere ? ' selected' : ''}>${t}</option>`).join('')}</select><button class="btn btn-ghost btn-sm"${deep && deep.busy ? ' disabled' : ''}>Search</button></form>
      <div role="status" class="wr-muted">${!deep ? '' : deep.busy ? 'Reading the opinions…' : deep.err ? esc(deep.err) : cards.length ? '' : 'No opinion has these words together. Try fewer words.'}</div>
      ${cards.join('')}${deep && deep.more && cards.length ? `<p class="wr-muted"><a href="${esc(deep.more)}" target="_blank" rel="noopener">All matching opinions</a></p>` : ''}</section>`;
    async function searchDeep(where) {
      const q = $('wr-q').value.trim(), tok = searchTok, mine = deep = { q, where, busy: true };
      deepWhere = where; results = results.filter(r => !r.deep); drawResults(q);
      const R = await SRC().inside(where, q).catch(e => ({ rows: [], err: /connector|word|NOT|quote/i.test(e.message) ? e.message : 'The opinions couldn’t load. Try again.' }));
      if (tok !== searchTok || mine !== deep) return;
      Object.assign(deep, { busy: false, more: R.more, err: R.err });
      const have = new Set(R.rows.map(r => srcKey(r.x)));
      results = results.filter(r => !have.has(srcKey(r.x))).concat(R.rows.map(r => Object.assign(r, { deep: true, x: Object.assign(r.x, { short: r.x.short || CITE().caseShort(r.x.name) }) })));
      drawResults(q);
    }
    res.addEventListener('submit', e => { const s = e.target.querySelector('#wr-dw'); if (s) { e.preventDefault(); open = null; searchDeep(s.value); } });
    async function drawPassages(box, id, q) {
      const lower = (results.find(r => r.x.ct && r.x.id === id) || {}).x, d = await (lower ? lowerOpinion(lower) : pagedOpinion(id));
      if (!box.isConnected) return;
      if (!d) { box.innerHTML = '<p class="wr-muted">The opinion text isn’t on this site for this case yet, so quote it from the case page or the PDF and add the pin page by hand.</p>'; return; }
      const cite = /^\d{1,4}\s.*\d$/.test(q.trim()) && exact, list = cite ? [] : passages(d, q, 6);      // a cite says nothing about the words to quote
      box.innerHTML = `<div class="wr-pl">${cite ? 'Search the opinion for the words to quote' : list.length ? lower ? 'Passages from the opinion that match' : 'Passages from the opinion that match, with their U.S. Reports page' : 'No sentence in the opinion matches these words'}</div>
        ${list.map((s, j) => `<div class="wr-pas" data-j="${j}"><p>${esc(s.t)}</p><div class="wr-pasm"><span>${esc(whoOf(s))}${s.pg != null ? (lower && lower.pd ? ', ¶ ' : ', at ') + esc(s.pg) : ''}</span><button type="button" class="btn btn-ghost btn-sm" data-qt="${j}" title="Select part of the passage first to quote only that part">Insert quote</button></div></div>`).join('')}
        <form class="wr-osrch"><input type="search" aria-label="Search this opinion" placeholder="Search this opinion" value="${esc(box.dataset.q || '')}"><button class="btn btn-ghost btn-sm">Search</button></form>`;
      box._list = list;
      box.querySelector('form').onsubmit = e => { e.preventDefault(); box.dataset.q = e.target.querySelector('input').value; drawPassages(box, id, box.dataset.q || q); };
    }
    const whoOf = s => { const a = CITE().authorName(s.a).replace(/^(?:Chief )?Justice\s+/i, ''); return (a ? a + ' ' : '') + ({ majority: 'majority', dissent: 'dissent', concurrence: 'concurrence', part: 'separate opinion' }[s.k] || s.k || ''); };
    // the source record joins the draft; what the author changed in it (its short name, an act's name) stays
    function keep(x) { const key = srcKey(x), old = st.src[key]; st.src[key] = Object.assign({}, old || {}, x, old && old.short ? { short: old.short } : {}, old && x.k === 'b' ? old : {}); return key; }
    // the words picked inside a passage, or all of it: {t, from, to}
    function picked(pEl, text) {
      const sel = getSelection();
      if (sel.rangeCount && !sel.isCollapsed && pEl.contains(sel.anchorNode) && pEl.contains(sel.focusNode)) {
        const p = sel.toString().trim(), at = text.indexOf(p);
        if (p.length > 3 && at >= 0) return { t: p, from: at, to: at + p.length };
      }
      return { t: text, from: 0, to: text.length };
    }
    res.addEventListener('mousedown', e => { if (e.target.closest('[data-c],[data-qt],[data-qx],[data-df]')) e.preventDefault(); });
    res.addEventListener('click', async e => {
      const o = e.target.closest('[data-open]');
      if (o) { open = open === o.dataset.open ? null : o.dataset.open; drawResults($('wr-q').value.trim()); return; }
      const c = e.target.closest('[data-c]');
      if (c) {
        const r = shown()[+c.dataset.c]; if (!r) return;
        const x = r.row && !r.x.cite ? await caseSource(r.row) : r.x;
        insert({ cite: { s: keep(x), sig: 'See', pin: r.pin || '', paren: '' } });
        return;
      }
      const df = e.target.closest('[data-df]');
      if (df) {
        const d = defs && defs.rows[+df.dataset.df]; if (!d) return;
        const t = picked(df.closest('.wr-pas').querySelector('p'), d.text).t;   // before the case loads, while the selection stands
        const row = d.court ? null : await caseRow(d.id);
        const x = row ? await caseSource(row) : d.court ? SRC().circuitSource({ id: d.id, title: d.name, meta: [d.court, d.cite, d.year].join(' · ') }) : null;
        if (!x) return;
        if (!x.short) x.short = CITE().caseShort(x.name);
        insert({ quote: unwrap(t), cite: { s: keep(x), pin: d.page ? String(d.page) : '', sig: '', paren: '' } });
        return;
      }
      const qx = e.target.closest('[data-qx]');
      if (qx) {
        const r = results.find(r => srcKey(r.x) === qx.closest('[data-text]').dataset.text), t = r && r.text[+qx.dataset.qx]; if (!t) return;
        insert({ quote: picked(qx.closest('.wr-pas').querySelector('p'), t).t.replace(r.pins ? /(?:[;,]\s*(?:or|and)|[;,:—])\s*$/ : /$^/, ''), cite: { s: keep(r.x), pin: (r.pins && r.pins[+qx.dataset.qx]) || '', sig: '', paren: '' } });
        return;
      }
      const qb = e.target.closest('[data-qt]');
      if (qb) {
        const box = qb.closest('[data-pas]'), s = box && box._list && box._list[+qb.dataset.qt]; if (!s) return;
        const pEl = qb.closest('.wr-pas').querySelector('p');
        // a selection inside the passage quotes only that part
        const { t, from, to } = picked(pEl, s.t);
        const lower = (results.find(r => r.x.ct && r.x.id === box.dataset.pas) || {}).x;
        const row = lower ? null : (results.find(r => r.x.k === 'c' && r.x.id === box.dataset.pas) || {}).row || await caseRow(box.dataset.pas);
        if (!row && !lower) return;
        const key = keep(lower || await caseSource(row));
        insert({ quote: unwrap(t), cite: { s: key, pin: pinFor(s, from, to), sig: '', paren: CITE().opinionParen(s.a, s.k) } });
      }
    });
    $('wr-sf').addEventListener('submit', e => { e.preventDefault(); clearTimeout(search.t); open = null; search($('wr-q').value); });
    $('wr-q').addEventListener('input', () => { clearTimeout(search.t); search.t = setTimeout(() => { open = null; search($('wr-q').value); }, 450); });
    app.querySelectorAll('.wr-chip[data-f]').forEach(b => b.addEventListener('click', () => { filter = b.dataset.f; app.querySelectorAll('.wr-chip[data-f]').forEach(x => x.setAttribute('aria-pressed', x === b)); drawResults($('wr-q').value.trim()); }));

    /* ---- a source typed in by hand */
    let addKind = 'b';
    function drawAdd() {
      const K = SRC().KINDS;
      $('wr-addf').innerHTML = `<form class="wr-addform"><div class="wr-filters">${Object.keys(K).map(k => `<button type="button" class="wr-chip" data-k="${k}" aria-pressed="${k === addKind}">${esc(K[k].name)}</button>`).join('')}</div>
        <div class="wr-flds">${SRC().fields(addKind)}</div><p class="wr-wbox" hidden></p><button class="btn btn-primary btn-sm">Insert citation</button></form>`;
      $('wr-addf').querySelectorAll('[data-k]').forEach(b => b.onclick = () => { addKind = b.dataset.k; drawAdd(); });
      $('wr-addf').querySelector('form').onsubmit = e => {
        e.preventDefault();
        const r = SRC().read(addKind, Object.fromEntries(new FormData(e.target).entries())), w = e.target.querySelector('.wr-wbox');
        if (r.err) { w.textContent = r.err; w.hidden = false; return; }
        insert({ cite: { s: keep(r.x), sig: '', pin: r.pin || '', paren: '' } });
        $('wr-add').open = false; drawAdd();
      };
    }
    $('wr-add').addEventListener('toggle', () => { if ($('wr-add').open) drawAdd(); });

    /* ---- the research project for this draft */
    function projectData() {
      const nums = citedNums(), quotes = [];
      // quotations in the text: the quoted words just before a footnote whose first citation is a case or article
      ed.querySelectorAll('sup.fn').forEach(sup => {
        const prev = sup.previousSibling;
        const m = prev && prev.nodeType === 3 && /“([^”]{12,1500})”\s*$/.exec(prev.data);
        const first = citeOrder.find(c => c.fn === order.indexOf(sup.dataset.id) + 1);
        if (!m || !first) return;
        const x = st.src[first.s];
        quotes.push({ t: m[1], c: CITE().plain(x, first.pin), h: x.k === 'c' && !x.ct ? srcHref(x) + '?tab=opinion' : srcHref(x) });
      });
      const cites = Object.keys(nums).map(k => { const x = st.src[k]; return x && { c: CITE().plain(x), h: srcHref(x), k: x.k, n: [...nums[k]].sort((a, b) => a - b) }; }).filter(Boolean);
      return { id: st.id, title: titleEl.value.trim() || 'Untitled draft', proj: st.proj, cites, quotes };
    }
    function syncProject() {
      if (!ed.isConnected) return;
      script('app-projects.js').then(() => {
        if (!window.LexProjects || !LexProjects.syncDraft) return;
        const pid = LexProjects.syncDraft(projectData());
        if (pid && pid !== st.proj) { st.proj = pid; save(); }
      }).catch(() => {});
    }
    function drawProject() {
      const p = projectData();
      $('wr-tP').textContent = 'Project · ' + p.cites.length;
      $('wr-proj').innerHTML = `<div><div class="wr-ptitle">${esc(p.title)}</div><p class="wr-muted">Made from this draft. Every source you cite or quote lands here, and the project is in <a href="#/saved?tab=projects${st.proj ? '&id=' + encodeURIComponent(st.proj) : ''}" target="_blank" rel="noopener">My list › Projects</a> with its tags and exports.</p></div>`
        + (p.cites.length ? p.cites.map(c => `<div class="wr-card"><div class="wr-kind"><span>${{ c: 'Case', a: 'Article', s: 'Statute', r: 'Regulation', u: 'Constitution', b: 'Book', w: 'Web page' }[c.k] || 'Other source'}</span><span class="wr-badge">${c.n.length > 1 ? 'Footnotes' : 'Footnote'} ${c.n.join(', ')}</span></div><div class="wr-pc">${esc(c.c)}</div>${p.quotes.filter(q => c.h && (q.h === c.h || q.h.split('?')[0] === c.h)).map(q => `<div class="wr-pas"><p><i>“${esc(q.t)}”</i></p></div>`).join('')}</div>`).join('') : '<p class="wr-muted">Nothing cited yet.</p>');
    }
    const panes = [];
    const tab = t => {
      $('wr-tS').setAttribute('aria-selected', t === 's'); $('wr-tP').setAttribute('aria-selected', t === 'p'); $('wr-pS').hidden = res.hidden = t !== 's'; $('wr-proj').hidden = t !== 'p';
      for (const p of panes) { p.b.setAttribute('aria-selected', t === p.key); p.el.hidden = t !== p.key; if (t === p.key) p.draw(); }
      if (t === 'p') drawProject();
    };
    function addPane(key, label, el, draw) {
      const b = document.createElement('button'); b.type = 'button'; b.className = 'wr-tab'; b.setAttribute('role', 'tab'); b.setAttribute('aria-selected', 'false'); b.textContent = label;
      $('wr-tP').after(b); $('wr-proj').after(el); el.hidden = true; panes.push({ key, b, el, draw }); b.addEventListener('click', () => tab(key));
    }
    $('wr-tS').addEventListener('click', () => tab('s')); $('wr-tP').addEventListener('click', () => tab('p'));

    /* ---- views (Write here; the cite check and the export add theirs) */
    const views = { write: $('wr-write') };
    function addView(key, label, el) {
      views[key] = el; el.hidden = true; el.dataset.view = key;
      app.querySelector('#wr').appendChild(el);
      const b = document.createElement('button'); b.type = 'button'; b.dataset.v = key; b.textContent = label; b.setAttribute('aria-pressed', 'false');
      // the tabs keep a fixed order (Write, Check, Export) whichever module loaded first
      const rank = k => ['write', 'check', 'authorities', 'export'].indexOf(k) + 1 || 99;
      const next = [...$('wr-views').querySelectorAll('[data-v]')].find(x => rank(x.dataset.v) > rank(key));
      $('wr-views').insertBefore(b, next || null);
    }
    $('wr-views').addEventListener('click', e => { const b = e.target.closest('[data-v]'); if (b) show(b.dataset.v); });
    const onShow = {};
    function show(v) {
      save();
      for (const [k, el] of Object.entries(views)) el.hidden = k !== v;
      $('wr-views').querySelectorAll('[data-v]').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === v));
      if (onShow[v]) onShow[v]();
    }

    /* ---- start */
    ed.innerHTML = clean(st.html, false) || '<p><br></p>';
    try { document.execCommand('defaultParagraphSeparator', false, 'p'); } catch (e) { /* older browsers */ }
    sync();
    showWhere();
    drawResults('');
    addEventListener('beforeunload', save);
    addEventListener('hashchange', function leave() { removeEventListener('beforeunload', save); clearTimeout(saveTimer); save(); }, { once: true });
    // puts another copy of the draft (a kept version) in the editor
    function load(v) {
      Object.assign(st, JSON.parse(JSON.stringify({ html: v.html, fns: v.fns, cites: v.cites, src: v.src, n: Math.max(st.n, v.n || 1) })));
      if (v.title) titleEl.value = v.title;
      notesEl.innerHTML = ''; ed.innerHTML = clean(st.html, false) || '<p><br></p>'; saved = null; lastIns = null; sync(); save();
    }
    const keepNotes = () => order.forEach(id => { const b = noteText(id); if (b) st.fns[id] = Object.assign(st.fns[id] || {}, { h: b.innerHTML }); });
    function goNote(fid) { show('write'); const n = noteEl(fid); if (!n) return; n.scrollIntoView({ block: 'center', behavior: 'smooth' }); n.classList.add('flash'); setTimeout(() => n.classList.remove('flash'), 1400); const f = n.querySelector('.wr-ntext'); if (f) f.focus({ preventScroll: true }); }
    function goMarker(fid) { show('write'); backTo(fid); }
    return { st, ed, notesEl, sync, save, insert, undoIns, search, drawCites, addView, show, onShow, citeOrder: () => citeOrder, order: () => order, projectData, app,
      goNote, goMarker, noteText, caseIndex, opinion: (id, x) => x && x.ct ? lowerOpinion(x) : pagedOpinion(id), srcHref, toast, schedule,
      addPane, tab, unwrap, onSave, load, keepNotes, keep, quiet: () => { searchTok++; clearTimeout(search.t); $('wr-rc').textContent = ''; }, sentences, pinFor, whoOf, caseRow, caseSource, articleRecord, articleSource };
  }

  const EXTRAS = ['app-const-search.js', 'app-writer-sources.js', 'app-writer-tools.js', 'app-writer-check.js', 'app-writer-export.js'];   // laws and books; outline, find, versions and Word import; the cite and quote check and the export; each adds a view through LexWriter.extend
  function view(app, seg) {
    if (!window.LexWriterCite || !window.LexWriterSources || !view.extras) {
      return Promise.all([C().loadScriptOnce('app-writer-cite.js'), ...EXTRAS.map(f => C().loadScriptOnce(f).catch(() => null))])
        .then(() => { view.extras = true; return view(app, seg); });
    }
    if (live) { try { live.save(); } catch (e) { /* page already gone */ } live = null; }
    if (seg && seg[1]) viewDraft(app, decodeURIComponent(seg[1])); else viewList(app);
  }
  window.LexWriter = { view, extend: f => { hooks.push(f); if (live && live.ed.isConnected) f(live); }, get live() { return live; },
    _test: { clean, fitPages, sentences, passages, pinFor, listDrafts, loadDraft, storeDraft, newDraft, removeDraft } };
})();
