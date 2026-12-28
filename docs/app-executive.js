/* Public-domain executive materials. Keep page citations scoped to the displayed text. */
(() => {
  const {app, esc, loadScriptOnce} = window.LexCore;
  const root = '#/executive';
  const crumb = '<div class="crumbs"><a href="#/library">Library</a> / <a href="#/executive">Executive opinions</a></div>';
  const label = k => k === 'recent' ? 'Recent OLC opinions' : k === 'olc-supp' ? 'OLC supplemental 1' :
    k.replace('ag-', 'Attorney General vol. ').replace('olc-', 'OLC vol. ');
  async function load(key) {
    await loadScriptOnce(window.LexCore.bulkUrl('executive/' + key + '.js'));
    return window.EXECUTIVE[key];
  }
  async function view(seg, params) {
    const hash = location.hash;
    try {
      const {books, rows} = await load('index');
      if (hash !== location.hash) return;
      if (!seg[1]) {
        document.title = 'Executive opinions · Lex Constitutio';
        app.innerHTML = `<div class="page-head">${crumb}<h1>Executive opinions</h1>
          <p>Opinions of the Office of Legal Counsel and earlier opinions of the Attorneys General, constitutional topics first. The index is selective. Excerpts are read from scans by software, so check them against the linked volumes, and check for later developments.</p>${window.LexCore.cornerTabs?.('executive') || ''}
          <div class="toolbar" style="display:flex;flex-wrap:wrap;gap:12px;align-items:end;margin-top:12px"><label>Source <select class="select" id="ex-book"><option value="">All sources</option>
          <option value="ag">Attorneys General</option><option value="olc">Office of Legal Counsel</option>
          ${Object.keys(books).map(k => `<option value="${k}">${label(k)}</option>`).join('')}</select></label>
          <label>Title or year <input class="input" type="search" id="ex-search"></label></div></div>
          <section class="section" style="padding-top:20px"><div id="ex-list"></div></section>`;
        const select = document.getElementById('ex-book'), query = document.getElementById('ex-search');
        const render = () => {
          const k = select.value, q = query.value.trim().toLowerCase();
          const list = rows.filter(r => (!k || r.book === k || r.book.startsWith(k+'-') || (k === 'olc' && r.book === 'recent')) &&
            (r.title+' '+r.date).toLowerCase().includes(q));
          document.getElementById('ex-list').innerHTML = `<p class="muted-line">${list.length} indexed entries ${books[k] ? ' · <a href="'+esc(books[k])+'">Open source ↗</a>' : ''}</p>
            <ul class="mini-list">${list.map(r => `<li><a class="t" href="${root}/${r.id}">${esc(r.title)}</a><div class="m">${label(r.book)} · ${r.date}</div></li>`).join('')}</ul>`;
        };
        select.onchange = query.oninput = render;
        render();
        return;
      }
      const r = rows.find(row => row.id === seg[1]);
      if (!r) throw Error();
      const item = (await load(r.book))[r.id];
      let {links, text, url, kind} = item, nav = '';
      if (r.book.startsWith('olc-')) {
        const start = Number(url.split('#page=')[1]);
        const page = Number(params.get('page') || start);
        if (!Number.isInteger(page) || page < 1 || page > 2000) throw Error();
        const chunk = await load(r.book+'-pages-'+Math.floor((page-1)/32));
        const row = chunk.pages[(page-1)%32];
        links = row.links;
        text = [row.text];
        url = books[r.book]+'#page='+page;
        kind = page === start ? 'Opening page' : 'Volume page';
        const jump = (p,t) => `<a href="${root}/${r.id}?page=${p}">${t}</a>`;
        nav = `<p>${page > 1 ? jump(page-1,'Previous') : ''} · PDF page ${page} of ${chunk.total} · ${page < chunk.total ? jump(page+1,'Next') : ''}</p>
          <p>Navigation covers the whole volume and can cross opinion boundaries. ${jump(start,'Return to opening page')}</p>`;
      }
      if (hash !== location.hash) return;
      const heading = kind === 'Volume page' ? label(r.book) : r.title;
      document.title = heading+' · Lex Constitutio';
      app.innerHTML = `<div class="rd-wrap"><div class="reader">${crumb}<h1>${esc(heading)}</h1>
        <p class="publine">${kind === 'Volume page' ? '' : label(r.book)+' · '+r.date+' · '}${kind} · <a href="${esc(url)}">Source PDF ↗</a></p>
        <p class="attrib">Historical material. OCR can misread words and dates. Verify against the scan before quoting.</p>${nav}
        ${Object.keys(links).length ? '<h3>References detected in this text</h3><div class="tags">'+Object.entries(links).map(([name,href]) =>
          `<a class="tag" href="${esc(href)}">${esc(name)}</a>`).join('')+'</div>' : ''}
        <div class="reader-body">${text.map(p => '<p style="overflow-wrap:anywhere">'+esc(p)+'</p>').join('')}</div></div></div>`;
    } catch {
      if (hash === location.hash) app.innerHTML = crumb+'<p>Unable to load this entry.</p>';
    }
  }
  window.LexExecutive = {view};
})();
