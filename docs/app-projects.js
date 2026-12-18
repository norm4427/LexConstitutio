/* Research projects (#/saved?tab=projects). Store only references alongside folders,
   so folder renames and the corresponding project changes are one storage write. */
(function () {
  'use strict';
  const FK = 'cl-folders', NK = 'cl-chnotes:', base = '#/saved?tab=projects';
  const href = id => base + '&id=' + encodeURIComponent(id);
  const noteKey = n => NK + n.doc + '|' + n.ch;
  const types = {
    folders: ['Folders', '#/saved'], articles: ['Saved articles', '#/saved'],
    searches: ['Saved searches', '#/saved'], notes: ['Notes', '#/notes'], books: ['Casebooks', '#/casebooks']
  };
  const keys = Object.keys(types);
  const quantity = (n, noun, plural = noun + 's') => n + ' ' + (n === 1 ? noun : plural);
  const read = (key, fallback) => JSON.parse(localStorage.getItem(key)) ?? fallback;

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
      notes: notes.sort((a, b) => b.at - a.at)
    };
  }

  // Only accept the known schema. File content never chooses arbitrary storage keys.
  const str = x => typeof x === 'string';
  const strings = x => Array.isArray(x) && x.every(str);
  const obj = x => x && typeof x === 'object' && !Array.isArray(x);
  const validId = x => str(x) && /^[a-zA-Z0-9_-]+$/.test(x);
  function validate(d) {
    const f = d?.folders;
    if (d?.lexconstitutio !== 'research' || d.v !== 1 || !obj(f) || !strings(f.names) ||
        !obj(f.of) || !strings(Object.values(f.of)) || !strings(d.saved) ||
        !Array.isArray(f.projects ?? []) || !(f.projects ?? []).every(p =>
          validId(p?.id) && str(p.name) && str(p.memo) && keys.every(k => strings(p[k]))) ||
        !Array.isArray(d.searches) || !d.searches.every(s => str(s?.h) && /^#\/search(?:\?|$)/.test(s.h) &&
          str(s.t) && str(s.d) && (s.n == null || Number.isFinite(s.n))) ||
        !Array.isArray(d.books) || !d.books.every(b => validId(b?.id) && str(b.name) && str(b.desc ?? '') &&
          Number.isFinite(b.ts) && Number.isFinite(b.up) && Array.isArray(b.items) && b.items.every(x =>
            str(x?.h) || (str(x?.c) && str(x.n) && str(x.note ?? '') && str(x.cit ?? '') && (str(x.y ?? '') || Number.isFinite(x.y))))) ||
        !Array.isArray(d.notes) || !d.notes.every(n => str(n?.doc) && str(n.ch) && str(n.h) && str(n.title) &&
          str(n.chLabel ?? '') && str(n.author ?? '') && str(n.href) && n.href.startsWith('#/') && Number.isFinite(n.at))) {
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
      put('cl-casebooks', books);
      put('cl-searches', searches);
      put('cl-saved', merge(current.saved, data.saved));
      put(FK, f);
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

  function view(root, params, helpers) {
    const { esc, download, trailTabs, arts, toast } = helpers;
    const d = snapshot(), f = d.folders, projects = f.projects || [];
    const raw = localStorage.getItem(FK);
    const items = resources(d, arts());
    const id = params.get('id');
    const project = id ? projects.find(p => p.id === id) : projects[0];
    const $ = selector => root.querySelector(selector);
    const row = x => `<span>${esc(x.label)}${x.detail ? `<small>${esc(x.detail)}</small>` : ''}</span>`;
    const chosen = k => { const links = new Set(project[k]); return items[k].filter(x => links.has(x.id) || (k === 'articles' && project.folders.includes(x.folder))); };
    function section(k) {
      const [name, url] = types[k], links = new Set(project[k]);
      const selected = chosen(k);
      items[k].forEach(x => links.delete(x.id));
      if (!selected.length && !links.size) return '';
      return `<section class="rp-group"><h3>${name} <small>${selected.length}</small></h3>
        <ul>${selected.map(x => `<li>${x.url?.startsWith('#/') ? `<a href="${esc(x.url)}">${row(x)}</a>` : row(x)}</li>`).join('')}</ul>
        ${links.size ? `<small>${links.size} unavailable. <a href="${url}">View ${name.toLowerCase()}</a></small>` : ''}</section>`;
    }
    const sections = project && keys.map(section).join('');
    root.innerHTML = `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/saved">My list</a></div>
      <h1>Research projects</h1><p>Bring saved articles, searches, notes and casebooks together by topic. Stored in this browser only.</p>
      ${trailTabs('projects')}</div>
      <div class="rp-body">
        <div class="rp-bar">
          ${projects.length ? `<select class="select" aria-label="Choose a project" id="rp-select">
            ${!project ? '<option value="">Choose a project</option>' : ''}
            ${projects.map(p => `<option value="${esc(p.id)}"${p === project ? ' selected' : ''}>${esc(p.name)}</option>`).join('')}</select>` : ''}
          <button class="btn btn-primary btn-sm" id="rp-new">+ New project</button>
          ${project ? '<button class="btn btn-ghost btn-sm" id="rp-edit">Edit project</button>' : ''}
        </div>
        ${project ? `<h2>${esc(project.name)}</h2>${project.memo ? `<p class="rp-memo">${esc(project.memo)}</p>` : ''}
          ${project.outline ? `<section class="rp-group rp-outline"><h3>Outline</h3><p class="rp-memo">${esc(project.outline)}</p></section>` : ''}
          ${(project.quotes || []).length ? `<section class="rp-group rp-quotes"><h3>Quotations <small>${project.quotes.length}</small></h3><ul>${project.quotes.map((q, i) => `<li><blockquote>“${esc(q.t)}”</blockquote><small>${esc(q.c)}${q.h ? ` · <a href="${esc(q.h)}">Open the passage</a>` : ''} · <button type="button" class="linklike" data-rmq="${i}">Remove</button></small></li>`).join('')}</ul></section>` : ''}
          ${sections || '<p>Choose Edit project to link items from My list.</p>'}
          <div class="rp-bar rp-export"><span>Export this project:</span><button class="btn btn-ghost btn-sm" id="rp-md">Markdown</button><button class="btn btn-ghost btn-sm" id="rp-html">Web page (HTML)</button></div>` :
          `<h2>${id ? 'Project unavailable in this browser' : 'Start with a research question'}</h2>
           <p>Create a project and select the materials you want to keep together. Link a folder to include any articles you save there later.</p>`}
        <div class="rp-links">Browse ${[['Saved items', '#/saved'], types.notes, types.books].map(([label, url]) => `<a href="${url}">${label}</a>`).join(' · ')}</div>
        <details class="rp-backup"><summary>Back up or restore research</summary>
          <p>The file includes <b>all</b> projects, folders, saved articles and searches, notes and casebooks in this browser. Keep it private. Reading history and highlights are excluded.</p>
          <div class="rp-bar"><button class="btn btn-ghost btn-sm" id="rp-download">Download backup</button>
          <button class="btn btn-ghost btn-sm" id="rp-restore">Restore backup</button><input type="file" accept=".json,application/json" hidden></div>
          <p role="status"></p>
        </details>
      </div><dialog id="rp-dialog" aria-labelledby="rp-title"></dialog>`;
    if (projects.length) $('#rp-select').onchange = e => { if (e.target.value) location.hash = href(e.target.value); };
    $('#rp-new').onclick = () => edit(null);
    if (project) $('#rp-edit').onclick = () => edit(project);
    // export one project: its question, outline and linked materials with links back to the site
    const abs = u => u && u.startsWith('#/') ? location.origin + '/' + u : u || '';
    const fname = ext => 'lex-project-' + (project.name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'untitled') + '.' + ext;
    const quotes = () => (project.quotes || []).map(q => ({ label: `“${q.t}”`, detail: q.c, url: q.h }));
    const parts = () => [['Quotations', quotes()], ...keys.map(k => [types[k][0], chosen(k)])].filter(([, xs]) => xs.length);
    if (project) root.querySelectorAll('[data-rmq]').forEach(b => b.onclick = () => {
      const list = projects.map(x => x === project ? { ...x, quotes: x.quotes.filter((_, i) => i !== +b.dataset.rmq) } : x);
      try { localStorage.setItem(FK, JSON.stringify({ ...f, projects: list })); } catch (e) { return; }
      view(root, params, helpers);
    });
    if (project) $('#rp-md').onclick = () => {
      const md = s => String(s || '').replace(/([\\`*_[\]])/g, '\\$1');
      const out = [`# ${md(project.name)}`, project.memo ? '\n' + md(project.memo) : '', project.outline ? '\n## Outline\n\n' + project.outline : '',
        ...parts().map(([name, xs]) => `\n## ${name}\n\n` + xs.map(x => `- ${x.url ? `[${md(x.label)}](${abs(x.url)})` : md(x.label)}${(x.full || x.detail) ? `  \n  ${md(x.full || x.detail).replace(/\n+/g, ' ')}` : ''}`).join('\n')),
        `\n---\nExported from Lex Constitutio (${location.origin}) on ${new Date().toISOString().slice(0, 10)}.\n`];
      download(fname('md'), out.filter(Boolean).join('\n'), 'text/markdown');
    };
    if (project) $('#rp-html').onclick = () => {
      const body = `<h1>${esc(project.name)}</h1>${project.memo ? `<p style="white-space:pre-wrap">${esc(project.memo)}</p>` : ''}${project.outline ? `<h2>Outline</h2><p style="white-space:pre-wrap">${esc(project.outline)}</p>` : ''}`
        + parts().map(([name, xs]) => `<h2>${esc(name)}</h2><ul>${xs.map(x => `<li>${x.url ? `<a href="${esc(abs(x.url))}">${esc(x.label)}</a>` : esc(x.label)}${(x.full || x.detail) ? `<br><small>${esc(x.full || x.detail)}</small>` : ''}</li>`).join('')}</ul>`).join('')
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
        dialog.innerHTML = `<h2 id="rp-title">Restore research?</h2>
          <p>This backup contains ${quantity(data.folders.projects?.length || 0, 'project')}, ${quantity(data.folders.names.length, 'folder')},
          ${quantity(data.saved.length, 'article')}, ${quantity(data.searches.length, 'search', 'searches')},
          ${quantity(data.notes.length, 'note')} and ${quantity(data.books.length, 'casebook')}.</p>
          <p>Only missing items will be added. Existing versions and article filing take priority.
          Folders with the same name are combined.</p>
          <div class="rp-bar"><button class="btn btn-ghost btn-sm" id="rp-cancel">Cancel</button>
          <button class="btn btn-primary btn-sm" id="rp-confirm">Add missing items</button></div>`;
        $('#rp-cancel').onclick = () => dialog.close();
        $('#rp-confirm').onclick = () => {
          dialog.close();
          try { restore(data); } catch (e) { status.textContent = e.message; }
        };
        dialog.showModal();
      } catch (e) {
        status.textContent = e instanceof SyntaxError ? 'This file is not a JSON backup.' : e.message;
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
        for (const missing of selected) if (!available.has(missing)) choices.push({ id: missing, label: 'Unavailable · ' + missing });
        return choices.length ? `<fieldset><legend>${types[k][0]}</legend>${choices.map(x =>
          `<label><input type="checkbox" name="${k}" value="${esc(x.id)}"${selected.has(x.id) ? ' checked' : ''}>${row(x)}</label>`).join('')}</fieldset>` : '';
      }).join('');
      dialog.innerHTML = `<form><h2 id="rp-title">${p ? 'Edit project' : 'New project'}</h2>
        <label>Project name<input required class="input" name="title" autofocus value="${esc(p?.name)}"></label>
        <label>Research question or notes<textarea class="input" rows="2" name="memo">${esc(p?.memo)}</textarea></label>
        <label>Outline <small>Headings and points for your paper or memo, one per line</small><textarea class="input" rows="6" name="outline">${esc(p?.outline)}</textarea></label>
        ${groups ? `<p>Link a folder to include its current and future articles. Unchecking an item only removes the link.</p>
          <input class="input" type="search" aria-label="Filter materials" placeholder="Filter materials">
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
        for (const k of keys) updated[k] = form.getAll(k);
        save(p ? projects.map(x => x === p ? updated : x) : [updated, ...projects], updated.id);
      };
      dialog.showModal();
    }
  }

  window.LexProjects = { view };
})();
