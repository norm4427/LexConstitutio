/* Research projects (#/saved?tab=projects) and tags (#/saved?tab=projects&view=tags). Store only references alongside
   folders, so folder renames and the corresponding project changes are one storage write.
   Tags: short labels on anything saved (folders, saved articles and searches, notes, casebooks, project quotations), kept in
   cl-tags = {v: 1, of: {"<kind>:<id>": ["tag", ...]}} and included in the research backup; highlight tags stay on the
   highlights themselves (cl-hl:<doc>, app-annot.js) and are shown and edited here too.
   API for the readers: LexProjects.pick({rect, t, c, h}) shows "Add this quotation to" beside a selection (t = the quoted
   text, c = its citation, h = a #/ link to the passage); LexProjects.tags = {get, set, parse};
   LexProjects.syncDraft(draft) keeps the research project of an article-writer draft (app-writer.js): the sources it cites
   (p.cites, with their footnote numbers), the quotations in its text (quotes marked d: <draft id>) and a link back to the
   draft (p.draft). Drafts (cl-draft:<id>, listed in cl-drafts) are in the backup too. */
(function () {
  'use strict';
  if (window.LexProjects) return;   // app-research.js and LexCore keep separate script caches, so this file can load twice
  const FK = 'cl-folders', NK = 'cl-chnotes:', TK = 'cl-tags', HK = 'cl-hl:', base = '#/saved?tab=projects';
  const href = id => base + '&id=' + encodeURIComponent(id);
  const noteKey = n => NK + n.doc + '|' + n.ch;
  const types = {
    folders: ['Folders', '#/saved'], articles: ['Saved articles', '#/saved'],
    searches: ['Saved searches', '#/saved'], notes: ['Notes', '#/notes'], books: ['Casebooks', '#/casebooks']
  };
  const keys = Object.keys(types);
  const quantity = (n, noun, plural = noun + 's') => n + ' ' + (n === 1 ? noun : plural);
  const read = (key, fallback) => JSON.parse(localStorage.getItem(key)) ?? fallback;
  const safeRead = (key, fallback) => { try { return read(key, fallback); } catch (e) { return fallback; } };
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  /* ---------------------------------------------------------------- tags */
  // the same rules as highlight tags (app-annot.js): lower case, up to 30 characters each, up to 8 per item
  const parseTags = v => [...new Set((Array.isArray(v) ? v : String(v || '').split(','))
    .map(t => String(t).replace(/\s+/g, ' ').trim().toLowerCase().slice(0, 30)).filter(Boolean))].slice(0, 8);
  const tagKinds = [...keys, 'quotes'];
  const tagKeyRe = new RegExp('^(' + tagKinds.join('|') + '):.');
  const quoteId = (p, q) => p.id + '|' + (q.at || q.t.slice(0, 60));
  function tagStore() {
    const x = safeRead(TK, null);
    return x && typeof x === 'object' && x.of && typeof x.of === 'object' && !Array.isArray(x.of) ? x : { v: 1, of: {} };
  }
  // highlights keep their own tags: "highlights:<doc>|<highlight id>"
  function hlRef(id) {
    const i = id.lastIndexOf('|');
    return i > 0 ? { doc: id.slice(0, i), hid: id.slice(i + 1) } : null;
  }
  function getTags(kind, id) {
    if (kind === 'highlights') {
      const r = hlRef(id), h = r && (safeRead(HK + r.doc, []) || []).find(x => x && x.id === r.hid);
      return h && Array.isArray(h.tags) ? h.tags : [];
    }
    const v = tagStore().of[kind + ':' + id];
    return Array.isArray(v) ? v : [];
  }
  function setTags(kind, id, tags) {
    tags = parseTags(tags);
    try {
      if (kind === 'highlights') {
        const r = hlRef(id), all = r && safeRead(HK + r.doc, []), h = all && all.find(x => x && x.id === r.hid);
        if (!h) return false;
        if (tags.length) h.tags = tags; else delete h.tags;
        localStorage.setItem(HK + r.doc, JSON.stringify(all));
        return true;
      }
      const s = tagStore();
      if (tags.length) s.of[kind + ':' + id] = tags; else delete s.of[kind + ':' + id];
      localStorage.setItem(TK, JSON.stringify(s));
      return true;
    } catch (e) { return false; }
  }
  const chips = tags => tags.length ? `<span class="rp-tags">${tags.map(t => `<span>${esc(t)}</span>`).join('')}</span>` : '';
  // library documents whose reader route is known (app.js): a highlight's link opens its paragraph (?p=)
  function hlHref(doc, h) {
    const ch = encodeURIComponent(h.ch), p = Number.isFinite(+h.p1) ? '?p=' + (+h.p1) : '';
    if (doc.startsWith('book:')) return `#/library/book/${encodeURIComponent(doc.slice(5))}/${ch}${p}`;
    const route = { federalist: 'federalist', documents: 'doc', statutes: 'statute' }[doc];
    return route ? `#/library/${route}/${ch}${p}` : '';
  }
  function highlights() {
    const out = [];
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i);
      if (!k?.startsWith(HK)) continue;
      const doc = k.slice(HK.length), all = safeRead(k, []);
      if (Array.isArray(all)) for (const h of all) if (h && typeof h.t === 'string' && h.id) {
        out.push({ id: doc + '|' + h.id, label: h.t.length > 220 ? h.t.slice(0, 219) + '…' : h.t, full: h.t,
          detail: [h.cite, h.note].filter(Boolean).join(' · '), url: hlHref(doc, h), at: h.at || 0 });
      }
    }
    return out.sort((a, b) => b.at - a.at);
  }

  /* ---------------------------------------------------------------- quotations from the readers */
  function projectList() {
    const f = safeRead(FK, null);
    return f && Array.isArray(f.projects) ? f.projects : [];
  }
  // writes one quotation into a project (newest first). Returns the project, 'dup' or null.
  function addQuote(id, q, create) {
    let f;
    try { f = read(FK, null) || { names: [], of: {} }; } catch (e) { return null; }
    f.projects = Array.isArray(f.projects) ? f.projects : [];
    let p = f.projects.find(x => x.id === id);
    if (create) {
      p = { id: crypto.randomUUID(), name: create, memo: '', outline: '', quotes: [], folders: [], articles: [], searches: [], notes: [], books: [] };
      f.projects.unshift(p);
    }
    if (!p) return null;
    p.quotes = Array.isArray(p.quotes) ? p.quotes : [];
    if (p.quotes.some(x => x.t === q.t && (x.h || '') === (q.h || ''))) return 'dup';
    p.quotes = [{ t: q.t, c: q.c, h: q.h, at: Date.now() }, ...p.quotes].slice(0, 300);
    try { localStorage.setItem(FK, JSON.stringify(f)); } catch (e) { return null; }
    return p;
  }
  /* the research project of an article-writer draft: made on its first citation, named after the draft until renamed here.
     d: {id, title, proj, cites: [{c, h, k, n}], quotes: [{t, c, h}]}. Returns the project id, or null. */
  function syncDraft(d) {
    let f;
    try { f = read(FK, null) || { names: [], of: {} }; } catch (e) { return null; }
    f.projects = Array.isArray(f.projects) ? f.projects : [];
    const link = h => typeof h === 'string' && h.startsWith('#/') ? h : '';
    let p = (d.proj && f.projects.find(x => x.id === d.proj)) || f.projects.find(x => x.draft === d.id);
    if (!p) {
      if (!(d.cites || []).length && !(d.quotes || []).length) return null;
      p = { id: crypto.randomUUID(), name: d.title, memo: `Made from the draft “${d.title}” in the article writer.`, outline: '', quotes: [], folders: [], articles: [], searches: [], notes: [], books: [] };
      f.projects.unshift(p);
    }
    if (!p.draftTitle || p.name === p.draftTitle) p.name = d.title;
    p.draftTitle = d.title;
    p.draft = d.id;
    // a book or other source with no page here is listed without a link; a web page links out
    p.cites = (d.cites || []).filter(c => c.c).map(c => ({ c: String(c.c), h: link(c.h) || (/^https?:\/\//i.test(c.h || '') ? c.h : ''), k: /^[casrubwo]$/.test(c.k) ? c.k : 'a', n: (c.n || []).filter(Number.isFinite) }));
    const old = new Map((p.quotes || []).filter(q => q.d === d.id).map(q => [q.t + '|' + q.h, q.at]));
    const mine = (d.quotes || []).filter(q => q.t && link(q.h)).map(q => ({ t: String(q.t).slice(0, 4000), c: String(q.c || ''), h: q.h, d: d.id, at: old.get(q.t + '|' + q.h) || Date.now() }));
    p.quotes = [...mine, ...(p.quotes || []).filter(q => q.d !== d.id)].slice(0, 300);
    try { localStorage.setItem(FK, JSON.stringify(f)); } catch (e) { return null; }
    return p.id;
  }
  let picker = null;
  function closePick() {
    if (!picker) return;
    picker.el.remove(); picker.off(); clearTimeout(picker.tmr); picker = null;
  }
  // o: {rect (DOMRect of the selection), t, c, h}
  function pick(o) {
    closePick();
    const t = String(o.t || '').replace(/\s+/g, ' ').trim().slice(0, 4000), c = String(o.c || '').trim();
    const h = typeof o.h === 'string' && o.h.startsWith('#/') ? o.h : '';
    if (!t) return;
    const el = document.createElement('div');
    el.className = 'rp-pick'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'Add this quotation to a research project');
    const ps = projectList();
    el.innerHTML = `<div class="rp-pick-h">Add this quotation to</div>
      ${ps.length ? `<ul>${ps.map((p, i) => `<li><button type="button" data-pi="${i}">${esc(p.name)}<em>${quantity((p.quotes || []).length, 'quotation')}</em></button></li>`).join('')}</ul>`
        : '<p class="rp-pick-empty">You have no research projects yet. Name one to start it with this quotation.</p>'}
      <form class="rp-pick-new"><input class="input" placeholder="New project name" aria-label="New project name" maxlength="120"><button class="btn btn-primary btn-sm" type="submit">${ps.length ? 'Create' : 'Create and add'}</button></form>
      <p class="rp-pick-st" role="status"></p>`;
    document.body.appendChild(el);
    // beside the selection: above it on desktops, below on touch screens (the system's selection menu sits above)
    const r = o.rect || { top: innerHeight / 3, bottom: innerHeight / 3, left: innerWidth / 2, width: 0 };
    const coarse = matchMedia('(pointer: coarse)').matches, w = el.offsetWidth, ht = el.offsetHeight;
    let top = coarse || r.top - ht - 10 < 60 ? r.bottom + 10 : r.top - ht - 10;
    top = Math.max(8, Math.min(top, innerHeight - ht - 8));
    el.style.top = top + scrollY + 'px';
    el.style.left = Math.max(8, Math.min(innerWidth - w - 8, r.left + (r.width || 0) / 2 - w / 2)) + scrollX + 'px';
    const st = el.querySelector('.rp-pick-st');
    const done = (p, msg) => {
      if (p === 'dup') { st.textContent = 'That quotation is already in this project.'; return; }
      if (!p) { st.textContent = msg || 'Could not save: this browser’s storage is full or blocked.'; return; }
      el.querySelectorAll('ul, form, .rp-pick-empty').forEach(x => x.remove());
      el.querySelector('.rp-pick-h').textContent = 'Added';
      st.innerHTML = `Added to <a href="${esc(href(p.id))}">${esc(p.name)}</a>.`;
      picker.tmr = setTimeout(closePick, 4000);
    };
    el.addEventListener('click', e => {
      const b = e.target.closest('[data-pi]'); if (!b) return;
      const p = ps[+b.dataset.pi];
      done(p && addQuote(p.id, { t, c, h }), p ? null : 'That project changed in another tab. Reload and try again.');
    });
    el.querySelector('form')?.addEventListener('submit', e => {
      e.preventDefault();
      const name = e.target.querySelector('input').value.replace(/\s+/g, ' ').trim();
      if (!name) { e.target.querySelector('input').focus(); return; }
      done(addQuote(null, { t, c, h }, name));
    });
    const outside = e => { if (!el.contains(e.target)) closePick(); };
    const key = e => { if (e.key === 'Escape') closePick(); };
    setTimeout(() => { if (picker && picker.el === el) document.addEventListener('mousedown', outside); }, 0);
    document.addEventListener('keydown', key);
    addEventListener('hashchange', closePick);
    picker = { el, tmr: 0, off: () => { document.removeEventListener('mousedown', outside); document.removeEventListener('keydown', key); removeEventListener('hashchange', closePick); } };
    (el.querySelector('[data-pi]') || el.querySelector('input')).focus({ preventScroll: true });
  }

  /* ---------------------------------------------------------------- backup */
  const DK = 'cl-draft:';
  function drafts() {
    const out = [];
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i);
      if (!k?.startsWith(DK)) continue;
      const x = safeRead(k, null);
      if (x && x.v === 1 && x.id === k.slice(DK.length)) out.push(x);
    }
    return out.sort((a, b) => (b.up || 0) - (a.up || 0));
  }
  function snapshot() {
    const notes = [];
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i);
      if (k?.startsWith(NK)) {
        const n = read(k);
        if (n?.h && noteKey(n) === k) notes.push(n);
      }
    }
    return {
      lexconstitutio: 'research', v: 1,
      folders: read(FK, { names: [], of: {} }),
      saved: read('cl-saved', []), searches: read('cl-searches', []),
      books: read('cl-casebooks', { v: 1, books: [] }).books,
      notes: notes.sort((a, b) => b.at - a.at),
      tags: tagStore().of,
      drafts: drafts()
    };
  }

  // Only accept the known schema. File content never chooses arbitrary storage keys, and links must stay inside the site.
  const str = x => typeof x === 'string';
  const strings = x => Array.isArray(x) && x.every(str);
  const obj = x => x && typeof x === 'object' && !Array.isArray(x);
  const validId = x => str(x) && /^[a-zA-Z0-9_-]+$/.test(x);
  const validTags = v => strings(v) && v.length <= 8 && v.every(t => t.length && t.length <= 30);
  function validate(d) {
    const f = d?.folders;
    if (d?.lexconstitutio !== 'research' || d.v !== 1 || !obj(f) || !strings(f.names) ||
        !obj(f.of) || !strings(Object.values(f.of)) || !strings(d.saved) ||
        !Array.isArray(f.projects ?? []) || !(f.projects ?? []).every(p =>
          validId(p?.id) && str(p.name) && str(p.memo) && str(p.outline ?? '') && keys.every(k => strings(p[k])) &&
          Array.isArray(p.quotes ?? []) && (p.quotes ?? []).every(q => str(q?.t) && str(q.c ?? '') &&
            (q.h == null || q.h === '' || (str(q.h) && q.h.startsWith('#/'))) && (q.at == null || Number.isFinite(q.at))) &&
          (p.draft == null || validId(p.draft)) && (p.draftTitle == null || str(p.draftTitle)) &&
          (!window.LexReview || LexReview.valid(p)) && (p.cites == null || (Array.isArray(p.cites) && p.cites.every(c => str(c?.c) && str(c.h) && (!c.h || c.h.startsWith('#/') || /^https?:\/\//i.test(c.h)))))) ||
        !Array.isArray(d.searches) || !d.searches.every(s => str(s?.h) && /^#\/search(?:\?|$)/.test(s.h) &&
          str(s.t) && str(s.d) && (s.n == null || Number.isFinite(s.n))) ||
        !Array.isArray(d.books) || !d.books.every(b => validId(b?.id) && str(b.name) && str(b.desc ?? '') &&
          Number.isFinite(b.ts) && Number.isFinite(b.up) && Array.isArray(b.items) && b.items.every(x =>
            str(x?.h) || (str(x?.c) && str(x.n) && str(x.note ?? '') && str(x.cit ?? '') && (str(x.y ?? '') || Number.isFinite(x.y))))) ||
        !Array.isArray(d.notes) || !d.notes.every(n => str(n?.doc) && str(n.ch) && str(n.h) && str(n.title) &&
          str(n.chLabel ?? '') && str(n.author ?? '') && str(n.href) && n.href.startsWith('#/') && Number.isFinite(n.at)) ||
        !(d.tags == null || (obj(d.tags) && Object.entries(d.tags).every(([k, v]) => tagKeyRe.test(k) && k.length <= 600 && validTags(v)))) ||
        !(d.drafts == null || (Array.isArray(d.drafts) && d.drafts.length <= 500 && d.drafts.every(x => x?.v === 1 && validId(x.id) && str(x.title) && str(x.html) &&
          obj(x.fns) && obj(x.cites) && obj(x.src))))) {
      throw new Error('Choose a valid Lex Constitutio research backup.');
    }
  }

  function merge(local, incoming, by = x => x) {
    const ids = new Set(local.map(by));
    for (const x of incoming) if (!ids.has(by(x))) { local.push(x); ids.add(by(x)); }
    return local;
  }

  function restore(data) {
    const current = snapshot(), f = current.folders, incoming = data.folders;
    const additions = data.notes.map(n => [noteKey(n), { ...n, h: LexAnnot.sanitize(n.h) }]);
    const searches = merge(current.searches, data.searches, s => s.h);
    if (searches.length > 50) throw new Error('Restoring would exceed the limit of 50 saved searches. No changes made.');
    merge(f.names, incoming.names);
    f.projects = merge(f.projects || [], incoming.projects || [], p => p.id);
    const filed = new Set([...current.saved, ...Object.keys(f.of)]);
    const assignments = Object.entries(incoming.of).filter(([id]) => !filed.has(id));
    f.of = { ...f.of, ...Object.fromEntries(assignments) };
    const books = read('cl-casebooks', { v: 1, books: [] });
    merge(books.books, data.books, b => b.id);
    // tags: an item's tags are combined with the backup's (up to 8)
    const tags = tagStore();
    for (const [k, v] of Object.entries(data.tags || {})) {
      const both = parseTags([...(tags.of[k] || []), ...v]);
      if (both.length) tags.of[k] = both;
    }
    // Roll back earlier writes if, for example, notes push the browser over its quota.
    const written = [];
    function put(k, value, onlyNew = false) {
      const old = localStorage.getItem(k), next = JSON.stringify(value);
      if (next === old || (onlyNew && old != null)) return;
      localStorage.setItem(k, next);
      written.push([k, old]);
    }
    try {
      for (const [key, note] of additions) put(key, note, true);
      // drafts: only those missing from this browser are added (the writer cleans their markup when it opens them)
      const newDrafts = (data.drafts || []).filter(x => localStorage.getItem(DK + x.id) == null);
      for (const x of newDrafts) put(DK + x.id, x, true);
      if (newDrafts.length) {
        const ix = safeRead('cl-drafts', null), list = ix && Array.isArray(ix.d) ? ix.d : [];
        put('cl-drafts', { v: 1, d: [...list, ...newDrafts.map(x => ({ id: x.id, t: x.title, up: x.up || 0, w: x.w || 0, f: x.f || 0 }))] });
      }
      put('cl-casebooks', books);
      put('cl-searches', searches);
      put('cl-saved', merge(current.saved, data.saved));
      put(FK, f);
      if (Object.keys(tags.of).length) put(TK, tags);
    } catch (e) {
      for (const [k, old] of written.reverse()) {
        if (old == null) localStorage.removeItem(k);
        else localStorage.setItem(k, old);
      }
      throw new Error('Restore failed. Check available browser storage. No changes made.');
    }
    location.reload(); // refresh the app's cached saved set and counters
  }

  function resources(d, articles) {
    const f = d.folders, counts = new Map();
    const saved = d.saved.map(id => {
      const a = articles.get(id), folder = f.of[id];
      if (folder) counts.set(folder, (counts.get(folder) || 0) + 1);
      return { id, label: a?.t || id, folder, url: a && LexCore.articleHref(a),
        detail: a ? [a.a?.join(', '), a.y, folder].filter(Boolean).join(' · ') : 'Unavailable in the current index' };
    });
    return {
      folders: f.names.map(id => ({ id, label: id, detail: `${counts.get(id) || 0} saved` })),
      articles: saved,
      searches: d.searches.map(s => ({ id: s.h, label: s.t, url: s.h, detail: s.d })),
      notes: d.notes.map(n => {
        const t = document.createElement('template');
        t.innerHTML = n.h;
        const text = t.content.textContent.trim();
        return { id: noteKey(n), label: [...new Set([n.title, n.chLabel])].filter(Boolean).join(' · '),
          url: n.href, detail: text.length > 220 ? text.slice(0, 219) + '…' : text, full: text };
      }),
      books: d.books.map(b => {
        const count = b.items.filter(x => x.c).length;
        return { id: b.id, label: b.name, url: '#/casebooks/' + encodeURIComponent(b.id),
          detail: [quantity(count, 'case'), b.desc].filter(Boolean).join(' · ') };
      })
    };
  }

  /* ---------------------------------------------------------------- pages */
  // a row on the project and tags pages: the item, its tags and a Tags button that opens an inline editor
  const row = x => `<span>${esc(x.label)}${x.detail ? `<small>${esc(x.detail)}</small>` : ''}</span>`;
  const item = (kind, x, tags, inner) => `<li data-tk="${esc(kind)}" data-tid="${esc(x.id)}">${inner || (x.url?.startsWith('#/') ? `<a href="${esc(x.url)}">${row(x)}</a>` : row(x))}
    <div class="rp-tagrow">${chips(tags)}<button type="button" class="linklike rp-tagbtn">${tags.length ? 'Edit tags' : '+ Tag'}</button></div></li>`;
  function bindTagEditors(root, known, rerender) {
    root.addEventListener('click', e => {
      const b = e.target.closest('.rp-tagbtn'); if (!b) return;
      const li = b.closest('[data-tk]'), wrap = b.parentElement, kind = li.dataset.tk, id = li.dataset.tid;
      const tags = getTags(kind, id), offer = known.filter(t => !tags.includes(t)).slice(0, 12);
      wrap.innerHTML = `<form class="rp-tagform"><input class="input" maxlength="160" aria-label="Tags, separated by commas" placeholder="Tags, separated by commas" value="${esc(tags.join(', '))}">
        <button class="btn btn-primary btn-sm">Save</button><button type="button" class="btn btn-ghost btn-sm" data-cancel>Cancel</button>
        ${offer.length ? `<span class="rp-tagoffer">Add: ${offer.map(t => `<button type="button" class="linklike" data-add="${esc(t)}">${esc(t)}</button>`).join(' ')}</span>` : ''}</form>`;
      const form = wrap.querySelector('form'), input = form.querySelector('input');
      input.focus();
      form.onclick = ev => {
        const add = ev.target.closest('[data-add]');
        if (add) { input.value = parseTags(input.value + ',' + add.dataset.add).join(', '); add.remove(); input.focus(); }
        if (ev.target.closest('[data-cancel]')) rerender();
      };
      form.onkeydown = ev => { if (ev.key === 'Escape') rerender(); };
      form.onsubmit = ev => {
        ev.preventDefault();
        if (!setTags(kind, id, input.value)) { alert('Could not save the tags. Check available browser storage.'); return; }
        rerender();
      };
    });
  }
  const filterBar = (all, cur, url, untagged) => all.length ? `<div class="rc-chips rp-tagfilter" role="group" aria-label="Show items tagged">
    <a class="rc-chip${cur ? '' : ' on'}" href="${esc(url(''))}">All</a>${all.map(([t, n]) => `<a class="rc-chip${t === cur ? ' on' : ''}" href="${esc(url(t))}">${esc(t)} <span class="n">${n}</span></a>`).join('')}
    ${untagged ? `<a class="rc-chip${cur === ' none' ? ' on' : ''}" href="${esc(url(' none'))}">Untagged <span class="n">${untagged}</span></a>` : ''}</div>` : '';
  const tally = lists => {
    const n = new Map();
    for (const tags of lists) for (const t of tags) n.set(t, (n.get(t) || 0) + 1);
    return [...n.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  };
  const matches = (tags, cur) => !cur || (cur === ' none' ? !tags.length : tags.includes(cur));

  function tagsView(root, params, helpers) {
    const { download, trailTabs, arts } = helpers;
    const d = snapshot(), items = resources(d, arts());
    const groups = [...keys.map(k => [k, types[k][0], items[k]]),
      ['quotes', 'Project quotations', (d.folders.projects || []).flatMap(p => (p.quotes || []).map(q =>
        ({ id: quoteId(p, q), label: '“' + q.t + '”', detail: [q.c, p.name].filter(Boolean).join(' · '), url: q.h || href(p.id) })))],
      ['highlights', 'Highlights', highlights()]];
    for (const g of groups) for (const x of g[2]) x.tags = getTags(g[0], x.id);
    const every = groups.flatMap(g => g[2]);
    const cur = params.get('tag') || '', all = tally(every.map(x => x.tags)), known = all.map(([t]) => t);
    const untagged = every.filter(x => !x.tags.length).length;
    const url = t => base + '&view=tags' + (t ? '&tag=' + encodeURIComponent(t) : '');
    const shown = groups.map(([k, name, xs]) => [k, name, xs.filter(x => matches(x.tags, cur))]).filter(g => g[2].length);
    root.innerHTML = `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/saved">My list</a></div>
      <h1>Tags</h1><p>Label anything you have saved and see everything with one label together. Stored in this browser only.</p>
      ${trailTabs('projects')}</div>
      <div class="rp-body">
        <nav class="seg rp-views" aria-label="Projects or tags"><a href="${base}">Projects</a><a class="on" aria-current="page" href="${url('')}">Tags</a></nav>
        ${every.length ? `${all.length ? filterBar(all, cur, url, untagged) : '<p>No tags yet. Choose <b>+ Tag</b> beside any item below.</p>'}
          <input class="input rp-find" type="search" aria-label="Filter these items" placeholder="Filter these items">
          ${shown.map(([k, name, xs]) => `<section class="rp-group"><h3>${esc(name)} <small>${xs.length}</small></h3><ul>${xs.map(x => item(k, x, x.tags)).join('')}</ul></section>`).join('')
            || '<p>No items have this tag.</p>'}
          <p hidden class="rp-nomatch">No matches</p>
          <div class="rp-bar rp-export"><span>Export ${cur ? 'this list' : 'everything tagged'}:</span><button class="btn btn-ghost btn-sm" id="rp-tags-md">Markdown</button></div>`
        : '<p>Save articles or searches, write notes, make casebooks or keep quotations in a project, then tag them here.</p>'}
        <div class="rp-links">Browse ${[['Saved items', '#/saved'], types.notes, types.books].map(([label, u]) => `<a href="${u}">${label}</a>`).join(' · ')}</div>
      </div>`;
    const rerender = () => { const y = scrollY; tagsView(root, params, helpers); scrollTo(0, y); };
    bindTagEditors(root.querySelector('.rp-body'), known, rerender);
    const find = root.querySelector('.rp-find');
    if (find) find.oninput = () => {
      const q = find.value.trim().toLowerCase();
      for (const s of root.querySelectorAll('.rp-group')) {
        for (const li of s.querySelectorAll('li')) li.hidden = !li.textContent.toLowerCase().includes(q);
        s.hidden = !s.querySelector('li:not([hidden])');
      }
      root.querySelector('.rp-nomatch').hidden = !!root.querySelector('.rp-group:not([hidden])');
    };
    const md = s => String(s || '').replace(/([\\`*_[\]])/g, '\\$1');
    const abs = u => u && u.startsWith('#/') ? location.origin + location.pathname + u : u || '';
    const btn = root.querySelector('#rp-tags-md');
    if (btn) btn.onclick = () => {
      const list = shown.map(([k, name, xs]) => [name, cur ? xs : xs.filter(x => x.tags.length)]).filter(g => g[1].length);
      const out = [`# ${cur && cur !== ' none' ? 'Tagged “' + md(cur) + '”' : cur ? 'Untagged items' : 'Tagged items'}`,
        ...list.map(([name, xs]) => `\n## ${name}\n\n` + xs.map(x => `- ${x.url ? `[${md(x.label)}](${abs(x.url)})` : md(x.label)}` +
          `${(x.full || x.detail) ? `  \n  ${md(x.full || x.detail).replace(/\n+/g, ' ')}` : ''}${x.tags.length ? `  \n  Tags: ${md(x.tags.join(', '))}` : ''}`).join('\n')),
        `\n---\nExported from Lex Constitutio (${location.origin}) on ${new Date().toISOString().slice(0, 10)}.\n`];
      download('lex-tags' + (cur && cur !== ' none' ? '-' + cur.replace(/[^a-z0-9]+/g, '-') : '') + '.md', out.join('\n'), 'text/markdown');
    };
  }

  function view(root, params, helpers) {
    if (params.get('view') === 'tags') return tagsView(root, params, helpers);
    const { esc, download, trailTabs, arts, toast } = helpers;
    const d = snapshot(), f = d.folders, projects = f.projects || [];
    const raw = localStorage.getItem(FK);
    const items = resources(d, arts());
    const id = params.get('id');
    const project = id ? projects.find(p => p.id === id) : projects[0];
    const $ = selector => root.querySelector(selector);
    if (project && params.get('runs') && window.LexReview) {
      root.innerHTML = `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/saved">My list</a><span>/</span><a href="${base}">Research projects</a></div>
        ${trailTabs('projects')}</div><div class="rp-body">${LexReview.compare(project, params.get('runs').split(','))}</div>`;
      return;
    }
    const chosen = k => { const links = new Set(project[k]); return items[k].filter(x => links.has(x.id) || (k === 'articles' && project.folders.includes(x.folder))); };
    // tags: the project page can be narrowed to one tag (&tag=), and each item's tags are shown and edited in place
    for (const k of keys) for (const x of items[k]) x.tags = getTags(k, x.id);
    const quotes = project ? (project.quotes || []).map((q, i) => ({ q, i, tags: getTags('quotes', quoteId(project, q)) })) : [];
    const cur = (project && params.get('tag')) || '';
    const inProject = project ? [...keys.flatMap(k => chosen(k).map(x => x.tags)), ...quotes.map(x => x.tags)] : [];
    const all = tally(inProject), known = tally([...keys.flatMap(k => items[k].map(x => x.tags)), ...inProject]).map(([t]) => t);
    const tagUrl = t => href(project.id) + (t ? '&tag=' + encodeURIComponent(t) : '');
    function section(k) {
      const [name, url] = types[k], links = new Set(project[k]);
      const selected = chosen(k).filter(x => matches(x.tags, cur));
      items[k].forEach(x => links.delete(x.id));
      if (cur && !selected.length) return '';
      if (!selected.length && !links.size) return '';
      return `<section class="rp-group"><h3>${name} <small>${selected.length}</small></h3>
        <ul>${selected.map(x => item(k, x, x.tags)).join('')}</ul>
        ${links.size && !cur ? `<small>${links.size} unavailable. <a href="${url}">View ${name.toLowerCase()}</a></small>` : ''}</section>`;
    }
    const shownQuotes = quotes.filter(x => matches(x.tags, cur));
    const sections = project && keys.map(section).join('');
    root.innerHTML = `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/saved">My list</a></div>
      <h1>Research projects</h1><p>Bring saved articles, searches, notes and casebooks together by topic. Stored in this browser only.</p>
      ${trailTabs('projects')}</div>
      <div class="rp-body">
        <nav class="seg rp-views" aria-label="Projects or tags"><a class="on" aria-current="page" href="${base}">Projects</a><a href="${base}&view=tags">Tags</a></nav>
        <div class="rp-bar">
          ${projects.length ? `<select class="select" aria-label="Choose a project" id="rp-select">
            ${!project ? '<option value="">Choose a project</option>' : ''}
            ${projects.map(p => `<option value="${esc(p.id)}"${p === project ? ' selected' : ''}>${esc(p.name)}</option>`).join('')}</select>` : ''}
          <button class="btn btn-primary btn-sm" id="rp-new">+ New project</button>
          ${project ? '<button class="btn btn-ghost btn-sm" id="rp-edit">Edit project</button>' : ''}
        </div>
        ${project ? `<h2>${esc(project.name)}</h2>${project.memo ? `<p class="rp-memo">${esc(project.memo)}</p>` : ''}
          ${project.outline ? `<section class="rp-group rp-outline"><h3>Outline</h3><p class="rp-memo">${esc(project.outline)}</p></section>` : ''}
          ${project.draft ? `<p class="rp-draft"><a class="btn btn-ghost btn-sm" href="#/write/${esc(encodeURIComponent(project.draft))}">Open the draft in the article writer</a></p>` : ''}
          ${!cur && (project.cites || []).length ? `<section class="rp-group rp-cites"><h3>Cited in the draft <small>${project.cites.length}</small></h3><ul>${project.cites.map(c => `<li><a${c.h ? ` href="${esc(c.h)}"` : ''}><span>${esc(c.c)}<small>${(c.n || []).length > 1 ? 'Footnotes' : 'Footnote'} ${esc((c.n || []).join(', '))}</small></span></a></li>`).join('')}</ul></section>` : ''}
          ${all.length ? filterBar(all, cur, tagUrl, 0) : ''}
          ${shownQuotes.length ? `<section class="rp-group rp-quotes"><h3>Quotations <small>${shownQuotes.length}</small></h3><ul>${shownQuotes.map(({ q, i, tags }) =>
            item('quotes', { id: quoteId(project, q) }, tags, `<blockquote>“${esc(q.t)}”</blockquote><small>${esc(q.c)}${q.h ? ` · <a href="${esc(q.h)}">Open the passage</a>` : ''} · <button type="button" class="linklike" data-rmq="${i}">Remove</button></small>`)).join('')}</ul></section>` : ''}
          ${!cur && window.LexReview ? LexReview.panel(project) : ''}
          ${sections || (cur || project.rev || project.runs ? '' : '<p>Choose Edit project to link items from My list.</p>')}
          ${cur && !sections && !shownQuotes.length ? '<p>No items in this project have this tag.</p>' : ''}
          <div class="rp-bar rp-export"><span>Export this project:</span><button class="btn btn-ghost btn-sm" id="rp-md">Markdown</button><button class="btn btn-ghost btn-sm" id="rp-html">Web page (HTML)</button><button class="btn btn-ghost btn-sm" id="rp-file" title="Everything in the project, to open in another browser or send to a colleague">Project file</button></div>` :
          `<h2>${id ? 'Project unavailable in this browser' : 'Start with a research question'}</h2>
           <p>Create a project and select the materials you want to keep together. Link a folder to include any articles you save there later.
           In the opinion and library readers and the PDF reader, select a passage and choose <b>+ Project</b> to keep it here as a quotation with its citation.</p>`}
        <div class="rp-links">Browse ${[['Saved items', '#/saved'], types.notes, types.books].map(([label, url]) => `<a href="${url}">${label}</a>`).join(' · ')}</div>
        <details class="rp-backup"><summary>Back up, restore or open a project file</summary>
          <p>The file includes <b>all</b> projects with their reviewed results, folders, saved articles and searches, notes, casebooks, tags and article-writer drafts in this browser. Keep it private. Reading history and highlights are excluded.</p>
          <div class="rp-bar"><button class="btn btn-ghost btn-sm" id="rp-download">Download backup</button>
          <button class="btn btn-ghost btn-sm" id="rp-restore">Open a backup or project file</button><input type="file" accept=".json,application/json" hidden></div>
          <p role="status"></p>
        </details>
      </div><dialog id="rp-dialog" aria-labelledby="rp-title"></dialog>`;
    if (project && window.LexReview) LexReview.bind(root, project, () => { const y = scrollY; view(root, params, helpers); scrollTo(0, y); });
    if (projects.length) $('#rp-select').onchange = e => { if (e.target.value) location.hash = href(e.target.value); };
    $('#rp-new').onclick = () => edit(null);
    if (project) $('#rp-edit').onclick = () => edit(project);
    if (project) bindTagEditors($('.rp-body'), known, () => { const y = scrollY; view(root, params, helpers); scrollTo(0, y); });
    // export one project: its question, outline and linked materials (with their tags) and links back to the site
    const abs = u => u && u.startsWith('#/') ? location.origin + location.pathname + u : u || '';
    const fname = ext => 'lex-project-' + (project.name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'untitled') + '.' + ext;
    const quoteItems = () => quotes.map(({ q, tags }) => ({ label: `“${q.t}”`, detail: q.c, url: q.h, tags }));
    const citeItems = () => (project.cites || []).map(c => ({ label: c.c, detail: ((c.n || []).length > 1 ? 'Footnotes ' : 'Footnote ') + (c.n || []).join(', '), url: c.h }));
    const parts = () => [['Quotations', quoteItems()], ['Cited in the draft', citeItems()], ...keys.map(k => [types[k][0], chosen(k)])].filter(([, xs]) => xs.length);
    if (project) root.querySelectorAll('[data-rmq]').forEach(b => b.onclick = () => {
      const gone = project.quotes[+b.dataset.rmq];
      const list = projects.map(x => x === project ? { ...x, quotes: x.quotes.filter((_, i) => i !== +b.dataset.rmq) } : x);
      try { localStorage.setItem(FK, JSON.stringify({ ...f, projects: list })); } catch (e) { return; }
      if (gone) setTags('quotes', quoteId(project, gone), []);
      view(root, params, helpers);
    });
    if (project) $('#rp-md').onclick = () => {
      const md = s => String(s || '').replace(/([\\`*_[\]])/g, '\\$1');
      const out = [`# ${md(project.name)}`, project.memo ? '\n' + md(project.memo) : '', project.outline ? '\n## Outline\n\n' + project.outline : '',
        ...parts().map(([name, xs]) => `\n## ${name}\n\n` + xs.map(x => `- ${x.url ? `[${md(x.label)}](${abs(x.url)})` : md(x.label)}${(x.full || x.detail) ? `  \n  ${md(x.full || x.detail).replace(/\n+/g, ' ')}` : ''}${x.tags?.length ? `  \n  Tags: ${md(x.tags.join(', '))}` : ''}`).join('\n')),
        `\n---\nExported from Lex Constitutio (${location.origin}) on ${new Date().toISOString().slice(0, 10)}.\n`];
      download(fname('md'), out.filter(Boolean).join('\n'), 'text/markdown');
    };
    // the project alone as a restorable file: the same shape as a full backup, and a list of what it holds with links and ids
    if (project) $('#rp-file').onclick = () => {
      const has = k => new Set(chosen(k).map(x => x.id)), saved = has('articles'), S = has('searches'), N = has('notes'), B = has('books');
      const at = window.LC_VER || '', site = at.length >= 8 ? `${at.slice(0, 4)}-${at.slice(4, 6)}-${at.slice(6, 8)}` : '';
      const refs = [...parts().flatMap(([kind, xs]) => xs.map(x => ({ kind, id: x.id || x.url || '', title: x.label, link: abs(x.url) }))),
        ...Object.entries(project.rev || {}).map(([k, r]) => ({ kind: r[0] ? 'Kept result' : 'Ruled-out result', id: k, title: r[2], link: abs(k) }))];
      const mine = (k, i) => i.startsWith('highlights:') ? false : i.startsWith('quotes:') ? quotes.some(x => 'quotes:' + quoteId(project, x.q) === i) : k.has(i);
      const tagged = new Set([...keys.flatMap(k => [...has(k)].map(i => k + ':' + i))]);
      download(fname('json'), JSON.stringify({
        lexconstitutio: 'research', v: 1,
        about: { project: project.name, made: new Date().toISOString(), from: location.origin, site, items: refs },
        folders: { names: f.names.filter(x => project.folders.includes(x)), of: Object.fromEntries(Object.entries(f.of).filter(([i, x]) => saved.has(i) && project.folders.includes(x))), projects: [project] },
        saved: d.saved.filter(i => saved.has(i)), searches: d.searches.filter(s => S.has(s.h)), notes: d.notes.filter(n => N.has(noteKey(n))), books: d.books.filter(b => B.has(b.id)),
        tags: Object.fromEntries(Object.entries(d.tags).filter(([i]) => mine(tagged, i))), drafts: d.drafts.filter(x => x.id === project.draft)
      }, null, 1), 'application/json');
    };
    if (project) $('#rp-html').onclick = () => {
      const body = `<h1>${esc(project.name)}</h1>${project.memo ? `<p style="white-space:pre-wrap">${esc(project.memo)}</p>` : ''}${project.outline ? `<h2>Outline</h2><p style="white-space:pre-wrap">${esc(project.outline)}</p>` : ''}`
        + parts().map(([name, xs]) => `<h2>${esc(name)}</h2><ul>${xs.map(x => `<li>${x.url ? `<a href="${esc(abs(x.url))}">${esc(x.label)}</a>` : esc(x.label)}${(x.full || x.detail) ? `<br><small>${esc(x.full || x.detail)}</small>` : ''}${x.tags?.length ? `<br><small>Tags: ${esc(x.tags.join(', '))}</small>` : ''}</li>`).join('')}</ul>`).join('')
        + `<hr><p><small>Exported from <a href="${esc(location.origin)}">Lex Constitutio</a> on ${new Date().toISOString().slice(0, 10)}.</small></p>`;
      download(fname('html'), `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>${esc(project.name)}</title><style>body{font:16px/1.5 Georgia,serif;max-width:46rem;margin:2rem auto;padding:0 1rem}small{color:#555}li{margin:.5rem 0}</style></head><body>${body}</body></html>`, 'text/html');
    };
    $('#rp-download').onclick = () => {
      const current = snapshot();
      download('lex-research-' + new Date().toISOString().slice(0, 10) + '.json', JSON.stringify(current, null, 1), 'application/json');
    };
    const file = $('input[type=file]'), status = $('[role=status]');
    $('#rp-restore').onclick = () => file.click();
    file.onchange = async () => {
      const input = file.files[0];
      file.value = '';
      if (!input) return;
      status.textContent = '';
      try {
        const data = JSON.parse(await input.text());
        if (!root.isConnected) return;
        validate(data);
        const dialog = $('#rp-dialog');
        const from = data.about && str(data.about.project) ? data.about : null, made = from && /^\d{4}-\d\d-\d\d$/.test(from.site) ? LexCore.fmtDate(from.site) : '';
        dialog.innerHTML = `<h2 id="rp-title">${from ? 'Add this project?' : 'Restore research?'}</h2>
          ${from ? `<p><b>${esc(from.project)}</b>${made ? `, from the site as it stood on ${esc(made)}. Links open today’s versions, and an article no longer listed shows as unavailable.` : ''}</p>` : ''}
          <p>This ${from ? 'file' : 'backup'} contains ${quantity(data.folders.projects?.length || 0, 'project')}, ${quantity(data.folders.names.length, 'folder')},
          ${quantity(data.saved.length, 'article')}, ${quantity(data.searches.length, 'search', 'searches')},
          ${quantity(data.notes.length, 'note')}, ${quantity(data.books.length, 'casebook')}, ${quantity(Object.keys(data.tags || {}).length, 'tagged item')} and ${quantity((data.drafts || []).length, 'draft')}.</p>
          <p>Only missing items will be added. Existing versions and article filing take priority.
          Folders with the same name are combined, and so are the tags on the same item.</p>
          <div class="rp-bar"><button class="btn btn-ghost btn-sm" id="rp-cancel">Cancel</button>
          <button class="btn btn-primary btn-sm" id="rp-confirm">Add missing items</button></div>`;
        $('#rp-cancel').onclick = () => dialog.close();
        $('#rp-confirm').onclick = () => {
          dialog.close();
          try { restore(data); } catch (e) { status.textContent = e.message; }
        };
        dialog.showModal();
      } catch (e) {
        status.textContent = e instanceof SyntaxError ? 'This file is not a backup or project file.' : e.message;
      }
    };

    function save(list, next) {
      if (localStorage.getItem(FK) !== raw) {
        alert('Your projects or folders changed in another tab. Reload before saving.');
        return;
      }
      try { localStorage.setItem(FK, JSON.stringify({ ...f, projects: list })); }
      catch (e) { alert('Could not save. Check available browser storage.'); return; }
      $('#rp-dialog').close();
      const target = next ? href(next) : base;
      if (location.hash === target) view(root, params, helpers);
      else location.hash = target;
      toast(next ? 'Project saved' : 'Project deleted');
    }

    function edit(p) {
      const dialog = $('#rp-dialog');
      const groups = keys.map(k => {
        const selected = new Set(p?.[k]), choices = [...items[k]];
        const available = new Set(choices.map(x => x.id));
        for (const missing of selected) if (!available.has(missing)) choices.push({ id: missing, label: 'Unavailable · ' + missing, tags: [] });
        return choices.length ? `<fieldset><legend>${types[k][0]}</legend>${choices.map(x =>
          `<label><input type="checkbox" name="${k}" value="${esc(x.id)}"${selected.has(x.id) ? ' checked' : ''}>${row(x)}${chips(x.tags || [])}</label>`).join('')}</fieldset>` : '';
      }).join('');
      dialog.innerHTML = `<form><h2 id="rp-title">${p ? 'Edit project' : 'New project'}</h2>
        <label>Project name<input required class="input" name="title" autofocus value="${esc(p?.name)}"></label>
        <label>Research question or notes<textarea class="input" rows="2" name="memo">${esc(p?.memo)}</textarea></label>
        <label>Outline <small>Headings and points for your paper or memo, one per line</small><textarea class="input" rows="6" name="outline">${esc(p?.outline)}</textarea></label>
        ${groups ? `<p>Link a folder to include its current and future articles. Unchecking an item only removes the link. The filter matches tags too.</p>
          <input class="input" type="search" aria-label="Filter materials" placeholder="Filter materials or tags">
          <div class="rp-choices">${groups}<p hidden>No matches</p></div>` :
          '<p>Save articles or searches, write notes or create casebooks, then edit this project to link them.</p>'}
        <div class="rp-bar">${p ? '<button type="button" id="rp-delete" class="btn btn-ghost btn-sm">Delete project</button>' : ''}
          <button type="button" id="rp-cancel" class="btn btn-ghost btn-sm">Cancel</button>
          <button class="btn btn-primary btn-sm">Save project</button></div></form>`;
      $('#rp-cancel').onclick = () => dialog.close();
      if (p) $('#rp-delete').onclick = () => {
        if (confirm(`Delete “${p.name}” and its project notes? All linked materials stay in My list.`)) save(projects.filter(x => x !== p));
      };
      if (groups) $('input[type=search]').oninput = e => {
        const q = e.target.value.trim().toLowerCase();
        for (const group of dialog.querySelectorAll('fieldset')) {
          for (const label of group.querySelectorAll('label')) label.hidden = !label.textContent.toLowerCase().includes(q);
          group.hidden = !group.querySelector('label:not([hidden])');
        }
        $('.rp-choices p').hidden = !!dialog.querySelector('fieldset:not([hidden])');
      };
      $('form').onsubmit = e => {
        e.preventDefault();
        const form = new FormData(e.target), name = form.get('title').trim();
        if (!name) { $('input[name=title]').focus(); return; }
        const updated = { id: p?.id || crypto.randomUUID(), name, memo: form.get('memo').trim(), outline: form.get('outline').replace(/\s+$/, ''), quotes: p?.quotes || [] };
        for (const k of ['rev', 'runs']) if (p?.[k]) updated[k] = p[k];   // reviewed results (app-review.js)
        if (p?.draft) Object.assign(updated, { draft: p.draft, draftTitle: p.draftTitle, cites: p.cites || [] });
        for (const k of keys) updated[k] = form.getAll(k);
        save(p ? projects.map(x => x === p ? updated : x) : [updated, ...projects], updated.id);
      };
      dialog.showModal();
    }
  }

  window.LexProjects = { view, pick, syncDraft, tags: { get: getTags, set: setTags, parse: parseTags }, _test: { validate, parseTags } };
})();
