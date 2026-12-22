/* Statutes > state regulations > what changed: #/code/regs/<st>/changes[?d=<date>], and "Earlier version" under a section.
   Loaded by app-state-regs.js for states with recorded changes. Files made by scripts/track_state_regs.py on the R2 mirror:
   regs/<st>/log.json [{from, to, c: [[kind, section, heading, chapter, new section]]}] and
   regs/<st>/old/<chapter>.json {section: [[date new words were first seen, heading, body]]}, both newest first. */
(function () {
  const C = window.LexCore, { app, esc, fmt } = C, K = window.LexStateRegs.kit;
  const KIND = [['a', 'New'], ['m', 'Amended'], ['r', 'Repealed or removed'], ['n', 'Renumbered']];
  const words = body => body.map(x => x[0] === 'p' ? x[1].map(p => typeof p === 'string' ? p : p[1]).join('') : x[0] === 'h' ? x[1] : x[0] === 'row' ? x[1].map(y => Array.isArray(y) ? y[0] : y).join(' | ') : '')
    .map(x => String(x).replace(/\s+/g, ' ').trim()).filter(Boolean);
  const old = (st, I, c) => K.data(st, I, 'old/' + K.file(c));

  function page(st, params, head) {
    K.index().then(X => { const I = X[st]; if (!I || !I.changes) throw new Error('No changes are recorded for that state yet.'); return K.data(st, I, 'log').then(L => [I, L]); }).then(([I, L]) => {
      const at = Math.max(0, L.findIndex(x => x.to === params.get('d'))), run = L[at];
      const url = to => `${K.ROOT}/${st}/changes?d=${to}`;
      const row = ([k, n, h, c, to]) => `<li>${k === 'r' || k === 'n' ? `<b>${esc(I.sec)}${esc(n)}</b> <span>${esc(h)}</span>${k === 'n' ? ` is now <a href="${K.href(st, c, to)}" data-to="${esc(to)}">${esc(I.sec)}${esc(to)}</a>` : ` <button type="button" class="link-btn" data-c="${esc(c)}" data-n="${esc(n)}">Read the old text</button>`}`
        : `<a href="${K.href(st, c, n)}"><b>${esc(I.sec)}${esc(n)}</b> <span>${esc(h)}</span></a>`}</li>`;
      app.innerHTML = `<div class="fade-in">${head(K.crumbs(`<a href="${K.ROOT}">State regulations</a>`, `<a href="${K.ROOT}/${st}">${esc(I.state)}</a>`, '<span>Changes</span>'), `Changes to the ${esc(I.name)}`,
        `Sections that were added, reworded, repealed or renumbered between two readings of the code. Amended sections show the earlier words beneath the current ones.`)}
        <section class="section code-body">
          ${L.length > 1 ? `<div class="seg rc-when">${L.slice(0, 12).map((x, i) => `<a href="${url(x.to)}"${i === at ? ' class="on"' : ''}>${esc(K.day(x.to))}</a>`).join('')}</div>` : ''}
          <p class="muted-line"><span>Between ${esc(K.day(run.from))} and ${esc(K.day(run.to))}: ${fmt(run.c.length)} section${run.c.length === 1 ? '' : 's'}</span></p>
          ${KIND.map(([k, label]) => { const R = run.c.filter(x => x[0] === k); return R.length ? `<h2>${label} <small class="muted">${fmt(R.length)}</small></h2><ul class="code-leaves rc-log">${R.map(row).join('')}</ul>` : ''; }).join('')}
          ${K.credit(I)}
        </section></div>`;
      app.querySelector('.code-body').addEventListener('click', e => {
        const b = e.target.closest('.link-btn'); if (!b) return;
        const li = b.closest('li'), was = li.querySelector('.rc-old');
        if (was) { was.hidden = !was.hidden; b.textContent = was.hidden ? 'Read the old text' : 'Hide the old text'; return; }
        old(st, I, b.dataset.c).then(O => {
          const v = (O[b.dataset.n] || []).find(x => x[0] === run.to);
          li.insertAdjacentHTML('beforeend', `<div class="rc-old usc-text">${v ? K.items(st, I, b.dataset.c, v[2]) : '<p>The old text was not kept.</p>'}</div>`);
          b.textContent = 'Hide the old text';
        }).catch(() => { b.textContent = 'The old text could not be loaded. Try again'; });
      });
    }).catch(K.fail);
  }

  // under each section on the page whose words changed: every earlier version, marked against the one that replaced it
  function earlier(el, st, I, c, P, meta) {
    return K.data(st, I, 'log').then(L => {
      if (!L.some(x => x.c.some(y => y[3] === c && y[0] === 'm'))) return;
      return Promise.all([old(st, I, c), C.loadScriptOnce('app-cfr-history.js')]).then(([O]) => {
        if (!el.isConnected) return;
        P.forEach(([n, , body]) => {
          const V = O[n], h = V && document.getElementById('s-' + n); if (!h) return;
          let end = h; while (end.nextElementSibling && !/^H[23]$/.test(end.nextElementSibling.tagName)) end = end.nextElementSibling;
          const all = [['', (meta.get(n) || [])[1] || '', body], ...V];
          end.insertAdjacentHTML('afterend', V.map((v, i) => `<details class="rc-was" data-i="${i}"><summary>Earlier version, replaced by ${esc(K.day(v[0]))}</summary></details>`).join(''));
          let d = end.nextElementSibling;
          V.forEach((v, i) => {
            d.addEventListener('toggle', e => {
              const box = e.currentTarget; if (!box.open || box.children.length > 1) return;
              const next = all[i];
              box.insertAdjacentHTML('beforeend', `<p class="muted-line"><span><del>Red</del> words were removed and <ins>green</ins> words were added.</span></p>${v[1] !== next[1] ? window.LexCFRMore.paraDiff([v[1]], [next[1]]) : ''}${window.LexCFRMore.paraDiff(words(v[2]), words(next[2]))}`);
            });
            d = d.nextElementSibling;
          });
        });
      });
    });
  }
  window.LexRegsChanges = { page, earlier };
})();
