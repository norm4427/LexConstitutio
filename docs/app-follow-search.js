/* Following a search of the opinions: #/search?type=mention (Supreme Court and courts of appeals) and type=stateop.
   A followed search is a "q:" entry in cl-follow (app-alerts.js, LexFollow), kept in this browser only:
     { l: label, t: followed or last seen, b: { base, from, seen: [ids], fresh: [[href, title, meta, passage]] } }
   base is the build of the index last searched. When a newer build is out, the search runs again over the decisions made
   since `from` (data/optext-recent.js and statetext-recent.js list the last year's); those not in `seen` are read, and
   the ones that match go to `fresh` until the reader marks them seen.
   Quotes and connectors are taken as written; plain words have to stand together in one paragraph (LexSurvey.every). */
(function () {
  'use strict';
  const C = window.LexCore, KEY = 'cl-follow', FIELDS = ['type', 'q', 'court', 'optype', 'author', 'st', 'level', 'after'];
  const MOST = 600, KEEP = 60, BACK = 120, DAY = 864e5;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  const read = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } };
  const write = F => { try { localStorage.setItem(KEY, JSON.stringify(F)); return true; } catch (e) { return false; } };
  const idOf = p => { const o = new URLSearchParams(); for (const k of FIELDS) if (p[k]) o.set(k, p[k]); return o.toString(); };
  const isState = id => new URLSearchParams(id).get('type') === 'stateop';
  // the build of the index now on the site
  const base = state => C.loadData(state ? 'statetext-meta' : 'optext-meta', state ? 'STATETEXT_META' : 'OPTEXT_META').then(M => M.base);

  /* Runs a followed search over the decisions since b.from; b null for a first look. Returns the new record. */
  async function run(id, b) {
    const p = Object.fromEntries(new URLSearchParams(id));
    await Promise.all(['app-search-text.js', 'app-boolean.js', 'app-state-survey.js'].map(f => C.loadScriptOnce(f)));
    const X = p.type === 'stateop' ? window.LexText.state : window.LexText, B = window.LexBool;
    await X.ensure();
    const R = await X.recent();
    if (!R) throw Error('Following a search isn’t available right now. Try again later.');
    let ast, words = null;
    if (B.detect(p.q)) ast = B.parse(p.q);
    else {
      const ph = X.phrases(p.q);
      if (ph) ast = B.parse(ph.q);
      else { const e = await window.LexSurvey.every(p.q, X); if (e) { ast = e.ast; words = e.words; } }
    }
    if (!ast || !B.retrieval(ast)) throw Error('Add a word that says what to look for.');
    // decisions can reach the site months after they were made, so the window starts well before the newest one
    const start = new Date(Date.parse(R.from + 'T00:00:00Z') + (365 - BACK) * DAY).toISOString().slice(0, 10);
    const from = b && b.from > R.from ? b.from : b ? R.from : start, typed = p.after && p.after.length === 4 ? p.after + '-01-01' : p.after || '';
    const filters = { court: p.court, optype: p.optype, author: p.author, st: p.st, level: p.level, after: typed > from ? typed : from };
    const hits = await X.bool(ast, { limit: MOST + 1, filters });
    if (hits.whole === false && hits.list) throw Error('This search leaves out some word endings. Use a narrower term to follow it.');
    if (!hits.rows && !hits.list || (hits.list || []).length > MOST) throw Error('This search matches too many decisions to follow. Add a word, or choose one court.');
    const list = hits.list || [], seen = new Set(b ? b.seen : []);
    let retry = false, fresh = b ? b.fresh || [] : [], ids = list.map(h => h.id);
    if (b) {
      const batch = list.filter(h => !seen.has(h.id)), asked = batch.slice();
      if (batch.length) {
        await X.snippets(batch, '', { n: batch.length, bool: ast, filters });
        // one that couldn't be read is looked at again next time
        if (batch.failed) {
          const failed = new Set(batch.failedIds || asked.map(h => h.id));
          ids = ids.filter(i => !failed.has(i));
          retry = true;
        }
        const date = h => (/\d{4}(-\d\d-\d\d)?$/.exec(h.meta) || [''])[0], have = new Set(fresh.map(f => f[0]));
        fresh = batch.filter(h => !have.has(h.href)).sort((x, y) => date(y).localeCompare(date(x))).map(h => [h.href, h.title, h.meta, h.snip || '']).concat(fresh).slice(0, KEEP);
      }
    }
    return { b: { base: X.FT.base, from: retry ? from : start, seen: ids, fresh, retry }, words };
  }

  /* Followed searches whose index has a newer build are run again, one at a time: at most `max` of them.
     Returns { changed, failed } */
  let busy = null;
  function update(max = 99) {
    return busy || (busy = (async () => {
      const keys = Object.keys(read()).filter(k => k.startsWith('q:')), out = { changed: 0, failed: 0 }, now = {};
      for (const k of keys) {
        const id = k.slice(2), s = isState(id), was = read()[k];
        try {
          now[s] = now[s] || await base(s);
          if (!was || !was.b || (was.b.base === now[s] && !was.b.retry)) continue;
          if (max-- <= 0) break;
          const { b } = await run(id, was.b), F = read();
          if (!F[k] || F[k].t !== was.t) continue;      // changed in the meantime: next time
          F[k].b = b;
          if (!write(F)) { out.failed++; continue; }
          if (b.retry) out.failed++;
          if (b.fresh.some(row => !(was.b.fresh || []).some(old => old[0] === row[0]))) out.changed++;
        } catch (e) { out.failed++; }
      }
      return out;
    })().finally(() => { busy = null; }));
  }

  /* The follow button of a search. el: an empty element; p: the search's fields; names: what its filters say */
  function mount(el, p, names) {
    const id = idOf(p), key = 'q:' + id;
    el.className = 'lcf-follow lfw-box';
    const draw = (note, focus) => {
      const F = read(), it = F[key], n = it && it.b && it.b.fresh ? it.b.fresh.length : 0;
      el.innerHTML = `<button type="button" class="btn btn-ghost btn-sm" aria-pressed="${!!it}" title="${it ? 'Stop following this search' : 'New decisions that match will be listed under Following'}">${it ? 'Following' : 'Follow this search'}</button>
        <span class="muted-line lcf-follow-note" role="status"><span>${note ? esc(note) : it ? (n ? `<a href="#/following">${n} new match${n === 1 ? '' : 'es'}</a>` : 'New decisions that match will be listed under <a href="#/following">Following</a>.') : ''}</span></span>`;
      const btn = el.querySelector('button');
      if (focus) btn.focus();
      btn.onclick = async () => {
        const G = read();
        if (G[key]) { delete G[key]; write(G); draw('', 1); window.LexFollow?.check(true); return; }
        btn.disabled = true;
        el.querySelector('[role=status]').textContent = 'Looking up the latest decisions…';
        try {
          const { b, words } = await run(id, null), H = read();
          H[key] = { l: [p.q, ...names].join(' · '), t: Date.now(), b };
          if (!write(H)) throw Error('This browser’s storage is full or blocked.');
          draw(words && words.length > 1 ? `New decisions with ${words.slice(0, -1).join(', ')} and ${words.at(-1)} in one paragraph will be listed under Following.` : '', el.contains(document.activeElement) || document.activeElement === document.body);
          C.loadScriptOnce('app-alerts.js').then(() => window.LexFollow.check(true)).catch(() => {});
        } catch (e) { draw(/load|fetch|network/i.test(e.message) ? 'The opinion index couldn’t load. Try again.' : e.message, 1); }
      };
    };
    draw();
  }

  window.LexFollowSearch = { mount, update, _run: run };
})();
