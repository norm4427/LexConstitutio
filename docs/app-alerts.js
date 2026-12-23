/* Two kinds of alert, both kept in this browser only: research alerts for saved article searches (LexAlerts, below)
   and following cases, doctrines, statutes and circuit splits (LexFollow, at the end of the file).

   Alerts keep exact article memberships across site versions. Each result set shares
   the same ID catalog and uses one bit per article, even for broad saved searches. */
(function () {
  'use strict';

  const ENABLED = 'cl-research-alerts-enabled';
  const SNAPSHOT = 'cl-research-alerts-snapshot';
  const SEARCHES = 'cl-searches';
  const PAGE_SIZE = 25;
  const EMPTY = { version: '', ids: [], searches: {} };
  let api, host, scheduled = false, checking = false, failed = false;

  const get = key => localStorage.getItem(key);
  function parse(raw, fallback) {
    try { return JSON.parse(raw) || fallback; } catch (e) { return fallback; }
  }
  const savedSearches = raw => parse(raw, []).filter(s => typeof s?.h === 'string' && /^#\/search(?:\?|$)/.test(s.h));
  const searchKey = s => JSON.stringify([s.h, s.d]);
  const paramsOf = s => new URLSearchParams(s.h.split('?')[1]);
  const newBits = length => new Uint8Array(Math.ceil(length / 8));
  const contains = (bits, index) => Boolean(bits.charCodeAt(index >> 3) & (1 << (index & 7)));
  const add = (bits, index) => { bits[index >> 3] |= 1 << (index & 7); };
  const pack = bits => btoa(String.fromCharCode(...bits));
  const packPending = bits => bits.some(Boolean) ? pack(bits) : '';
  const unpack = bits => bits ? atob(bits) : '';
  const yieldToPage = () => new Promise(resolve => setTimeout(resolve, 0));

  async function check() {
    scheduled = false;
    if (checking) return;
    let retry = false, changed = false;
    try {
      const enabled = get(ENABLED);
      if (!enabled) return;
      const rawSaved = get(SEARCHES);
      const rawSnapshot = get(SNAPSHOT);
      const previous = parse(rawSnapshot, EMPTY);
      const searches = savedSearches(rawSaved);
      const version = window.LC_VER || '';
      // A tab left open on an older deployment must not overwrite a newer baseline.
      if (previous.version > version) return;
      if (previous.version === version && searches.length === Object.keys(previous.searches).length &&
          searches.every(s => previous.searches[searchKey(s)])) return;

      checking = true;
      failed = false;
      const jobs = searches.map(s => ({ key: searchKey(s), query: api.readSearchState(paramsOf(s)) }));
      if (jobs.length) await api.prepareArticles();
      if (jobs.some(job => job.query.clause)) {
        const clauses = await api.loadClauses();
        if (!clauses?.ids) throw new Error('Missing clause index');
      }

      const ids = jobs.length ? api.articles().map(a => a.id) : [];
      const currentIndex = new Map(ids.map((id, i) => [id, i]));
      const oldIndex = new Map(previous.ids.map((id, i) => [id, i]));
      const rows = {};
      for (const { key, query } of jobs) {
        const old = previous.searches[key];
        if (old && previous.version === version) {
          rows[key] = old;
          continue;
        }
        await yieldToPage();
        const matched = newBits(ids.length), pending = newBits(ids.length);
        const oldMatched = unpack(old?.matched), oldPending = unpack(old?.pending);
        // Reading or marking an article unread must not introduce an index match.
        for (const article of api.match({ ...query, unread: 0 })) {
          const i = currentIndex.get(article.id);
          const before = oldIndex.get(article.id);
          add(matched, i);
          if (old && (before === undefined || !contains(oldMatched, before) || contains(oldPending, before))) add(pending, i);
        }
        rows[key] = { matched: pack(matched), pending: packPending(pending) };
      }
      // Dismissals, opt-outs and saved-search edits can happen while checks yield or load data.
      if (get(ENABLED) !== enabled || get(SEARCHES) !== rawSaved || get(SNAPSHOT) !== rawSnapshot) {
        retry = true;
      } else {
        localStorage.setItem(SNAPSHOT, JSON.stringify({ version, ids, searches: rows }));
        changed = true;
      }
    } catch (e) {
      failed = true;
    } finally {
      checking = false;
      if (changed || failed || retry) render();
      if (retry) refresh();
    }
  }

  function refresh() {
    if (scheduled || checking) return;
    scheduled = true;
    if (window.requestIdleCallback) requestIdleCallback(check, { timeout: 2000 });
    else setTimeout(check, 0);
  }

  function render() {
    const badge = document.getElementById('research-alert-count');
    let enabled = false, snapshot = EMPTY, searches = [], matches = [], count = 0;
    try {
      enabled = Boolean(get(ENABLED));
      searches = savedSearches(get(SEARCHES));
      if (enabled) snapshot = parse(get(SNAPSHOT), EMPTY);
      matches = searches.map(s => {
        const key = searchKey(s);
        const pending = unpack(snapshot.searches[key]?.pending);
        const unread = paramsOf(s).get('unread') === '1';
        const articles = [];
        if (pending) snapshot.ids.forEach((id, i) => {
          if (!contains(pending, i) || (unread && api.isRead(id))) return;
          count++;
          if (host?.isConnected && api.byId.has(id)) articles.push(api.byId.get(id));
        });
        return { s, key, articles };
      }).filter(row => row.articles.length);
    } catch (e) {
      failed = true;
    }
    if (badge) badge.textContent = count ? api.fmt(count) : '';
    const indicator = document.getElementById('research-alert-indicator');
    if (indicator) indicator.hidden = !count;
    if (!host?.isConnected) return;

    const focused = host.contains(document.activeElement) && document.activeElement.id;
    const open = new Set([...host.querySelectorAll('details[open]')].map(d => d.dataset.search));
    const { esc, fmt, articleHref } = api;
    const message = failed ? 'Research alerts could not be updated. Try again.' :
      enabled ? !searches.length ? 'Save an article search to receive alerts.' :
        checking || !snapshot.version ? 'Checking saved searches…' : !count ? 'No new matches.' : '' :
        'Find new articles that match your saved searches when you return. Alerts are stored in this browser.';
    host.innerHTML = '<h2 id="research-alert-heading" tabindex="-1">Research alerts</h2>' +
      (message ? '<p class="muted-line" role="status">' + message + '</p>' : '') +
      matches.map(({ s, key, articles }, i) => {
        const label = esc(s.t || 'All articles');
        return '<details class="research-alert" data-search="' + esc(key) + '"' + (open.has(key) ? ' open' : '') + '>' +
          '<summary>' + label + ' · ' + fmt(articles.length) + ' new ' + (articles.length === 1 ? 'match' : 'matches') + '</summary>' +
          '<div class="research-alert-actions"><a href="' + esc(s.h) + '">Open saved search</a>' +
          '<button type="button" class="btn btn-ghost btn-sm" data-dismiss-alert="' + i + '" aria-label="Dismiss matches for ' + label + '">Dismiss</button></div>' +
          '<ul class="mini-list"></ul><button type="button" class="btn btn-ghost btn-sm" data-more-alert hidden>Show more matches</button></details>';
      }).join('') +
      '<button type="button" class="btn btn-ghost btn-sm" id="research-alert-toggle">' + (enabled ? 'Disable alerts' : 'Enable alerts') + '</button>' +
      (enabled && failed ? ' <button type="button" class="btn btn-ghost btn-sm" id="research-alert-retry">Retry</button>' : '');
    window.LexFollow?.searchFeeds(host, searches);

    const toggle = host.querySelector('#research-alert-toggle');
    if (focused === 'research-alert-heading') host.querySelector('h2').focus();
    if (focused === 'research-alert-toggle') toggle.focus();
    toggle.onclick = () => {
      try {
        if (enabled) {
          localStorage.removeItem(ENABLED);
          localStorage.removeItem(SNAPSHOT);
          failed = false;
        } else {
          localStorage.removeItem(SNAPSHOT);
          localStorage.setItem(ENABLED, crypto.randomUUID());
          refresh();
        }
      } catch (e) { failed = true; }
      render();
      host.querySelector('#research-alert-toggle')?.focus();
    };
    const retry = host.querySelector('#research-alert-retry');
    if (retry) retry.onclick = refresh;
    host.querySelectorAll('details').forEach((details, i) => {
      const { key, articles } = matches[i];
      const list = details.querySelector('ul');
      const more = details.querySelector('[data-more-alert]');
      function appendMatches() {
        const start = list.childElementCount;
        list.insertAdjacentHTML('beforeend', articles.slice(start, start + PAGE_SIZE).map(a =>
          '<li><a class="t" href="' + esc(articleHref(a)) + '">' + esc(a.t) + '</a></li>'
        ).join(''));
        more.hidden = list.childElementCount >= articles.length;
        if (start) list.children[start]?.querySelector('a').focus();
      }
      details.ontoggle = () => { if (details.open && !list.childElementCount) appendMatches(); };
      if (details.open) appendMatches();
      more.onclick = appendMatches;
      details.querySelector('[data-dismiss-alert]').onclick = () => {
        try {
          const latest = parse(get(SNAPSHOT), EMPTY);
          if (!latest.searches[key]) return;
          // A check in another tab may have found new matches since this panel rendered.
          // Clear only the matches the reader was offered here.
          const dismissed = new Set(articles.map(a => a.id));
          const previous = unpack(latest.searches[key].pending);
          const remaining = newBits(latest.ids.length);
          latest.ids.forEach((id, index) => {
            if (contains(previous, index) && !dismissed.has(id)) add(remaining, index);
          });
          latest.searches[key].pending = packPending(remaining);
          localStorage.setItem(SNAPSHOT, JSON.stringify(latest));
        } catch (e) { failed = true; }
        render();
        (host.querySelector('summary') || host.querySelector('#research-alert-toggle')).focus();
      };
    });
  }

  window.LexAlerts = {
    init(core) {
      if (api) return;
      api = core;
      addEventListener('storage', e => {
        if (e.key === null || [ENABLED, SNAPSHOT, SEARCHES].includes(e.key)) {
          render();
          if (e.key !== SNAPSHOT) refresh();
        }
      });
      render();
      refresh();
    },
    mount(panel) {
      host = panel;
      render();
      refresh();
    },
    refresh,
    updateReadState: render
  };
})();

/* Follow: cases, doctrines, major federal statutes and circuit splits, and a notice on each visit when something
   followed has changed. Nothing leaves the browser: what is followed sits in localStorage, and the changes are worked
   out from the site's own data (data/follow/<n>.js, scripts/build_follow.py), compared with the snapshot kept when the
   reader followed the thing or last marked it seen. Changes appear after the site's data is rebuilt.
   - Cases are followed with the button app-flags.js draws on the case page (cl-following); this module keeps its own
     snapshot for each followed case under "c:<id>" in cl-follow, so it can also say when courts of appeals decisions
     cite it. Marking a case seen on its page, or following it again, resets that snapshot.
   - Doctrines (d:), statutes (s:) and splits (p:) are followed with LexFollow.mount() (called from app.js,
     app-doctrines.js and, for split pages, watchSplit()).
   - check() runs on every visit when anything is followed: it sets the dot on the My list star and the count in its
     menu, and once a session shows a small notice that names what changed.
   - Searches of the opinions (q:) are followed from the search page; app-follow-search.js runs them again and keeps
     the new matches, listed here with their passages.
   - section() adds the doctrines, statutes and splits, and the courts of appeals news for followed cases, to #/following.
   - feedFor() gives the feed for a saved article search when one exists (one topic, one journal or one clause). */
(function () {
  'use strict';
  const KEY = 'cl-follow', CASES = 'cl-following', NOTICE = 'cl-follow-notice', SHARDS = 32;
  const KINDS = {
    c: { one: 'case', href: id => `#/case/${id}?tab=citations` },
    d: { one: 'doctrine', href: id => `#/doctrines/${id}`, feed: id => 'doctrine-' + id },
    s: { one: 'statute', href: id => `#/statutes/${id}` },
    p: { one: 'circuit split', href: id => `#/split/${id}`, feed: () => 'circuit-splits' },
    r: { one: 'regulation', href: id => `#/code/cfr/${id}` },
    j: { one: 'justice', href: id => `#/justice/${id}` },
    k: { one: 'clause', href: id => `#/corner/constitution?c=${id}`, feed: id => 'clause-' + id },
    i: { one: 'state issue', href: id => `#/states/${id}` },
    a: { one: 'author', href: id => `#/author/${id}` },
    q: { one: 'search', href: id => `#/search?${id}` }      // a search of the opinions: app-follow-search.js keeps its record
  };
  const FLAGS = { r: 'Overruled', p: 'Overruled in part', o: 'Limited', y: 'Questioned' };
  const CERT = { P: 'is pending', D: 'was denied', G: 'was granted', R: 'was granted and decided without argument', V: 'was granted; the judgment was vacated and sent back', X: 'was dismissed' };
  const COURT = c => /^ca\d+$/.test(c) ? `${c.slice(2)}${({ 1: 'st', 2: 'nd', 3: 'rd' }[c.slice(2)] || 'th')} Cir.` : c === 'cadc' ? 'D.C. Cir.' : c === 'cafc' ? 'Fed. Cir.' : c.toUpperCase();
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n || 0).toLocaleString('en-US');
  const plural = (n, one, many) => `${fmt(n)} ${n === 1 ? one : (many || one + 's')}`;
  const day = t => new Date(t).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  function read(k) {
    try { const v = JSON.parse(localStorage.getItem(k)); return v && typeof v === 'object' && !Array.isArray(v) ? v : {}; } catch (e) { return {}; }
  }
  function write(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } }

  /* ---------------------------------------------------------------- the digest */
  function shardOf(key) {
    let h = 0x811c9dc5;
    for (let i = 0; i < key.length; i++) { h ^= key.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
    return h % SHARDS;
  }
  const shardP = {};
  function loadShard(i) {
    return shardP[i] || (shardP[i] = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = window.lcUrl(`data/follow/${i}.js`);
      s.onload = res; s.onerror = () => { delete shardP[i]; rej(new Error('follow data')); };
      document.body.appendChild(s);
    }));
  }
  function digest(keys) {
    const regs = keys.filter(k => k[0] === 'r'), rest = keys.filter(k => k[0] !== 'r' && k[0] !== 'q');
    return Promise.all([Promise.all([...new Set(rest.map(shardOf))].map(loadShard)), regs.length ? regSigs(regs) : null])
      .then(([, R]) => R ? Object.assign({}, window.FOLLOW || {}, R) : (window.FOLLOW || {}));
  }
  // CFR parts (r:<title>/<part>) aren't in the digest: their signature comes from the eCFR's version history
  // (app-cfr-history.js), asked at most every six hours per part and kept in this browser
  const REG = 'cl-follow-cfr', REG_TTL = 6 * 36e5;
  function regSigs(keys) {
    const cache = read(REG), out = {}, need = [];
    keys.forEach(k => { const c = cache[k]; if (Array.isArray(c) && Date.now() - c[1] < REG_TTL) out[k] = c[0]; else need.push(k); });
    if (!need.length) return Promise.resolve(out);
    const M = window.LexCFRMore ? Promise.resolve(window.LexCFRMore) : window.LexCore ? window.LexCore.loadScriptOnce('app-cfr-history.js').then(() => window.LexCFRMore) : Promise.reject(new Error('no reader'));
    return M.then(X => Promise.all(need.map(k => X.signature(k.slice(2)).then(sig => { out[k] = sig; cache[k] = [sig, Date.now()]; }).catch(() => {}))))
      .catch(() => {}).then(() => { write(REG, cache); return out; });
  }

  /* ---------------------------------------------------------------- what changed */
  const side = sig => String(sig || '').split('|').map(s => s ? s.split(' ').length : 0);
  function changes(k, was, now) {
    const out = [], kind = k[0];
    if (!was) return out;
    if (kind === 'q') return (was.fresh || []).length ? [{ k: 'new', t: `${plural(was.fresh.length, 'new decision')} match${was.fresh.length === 1 ? 'es' : ''}` }] : out;
    if (!now && kind === 'c') now = [0, 0, ''];   // the digest leaves out cases nothing cites or flags
    if (!now && kind === 'r') return out;          // the eCFR couldn't be asked this time
    if (!now && (kind === 'j' || kind === 'k' || kind === 'i' || kind === 'a')) return out;   // awaiting PC follow-data rebuild
    if (!now) return [{ k: 'neg', t: 'No longer in the site’s data' }];
    if (kind === 'c') {
      if (now[0] > was[0]) out.push({ k: 'new', t: `${plural(now[0] - was[0], 'more Supreme Court decision')} cite${now[0] - was[0] === 1 ? 's' : ''} it` });
      if (now[1] > was[1]) out.push({ k: 'new', t: `${plural(now[1] - was[1], 'more courts of appeals decision')} cite${now[1] - was[1] === 1 ? 's' : ''} it`, cc: 1 });
      const f0 = String(was[2] || '').replace('a', ''), f1 = String(now[2] || '').replace('a', '');
      if (f1 !== f0) out.push({ k: f1 ? 'neg' : 'new', t: f1 ? `Now flagged: ${FLAGS[f1] || f1}` : 'Its treatment flag was removed' });
      if (String(now[2] || '').includes('a') && !String(was[2] || '').includes('a')) out.push({ k: 'neg', t: 'Now relies on a precedent the Court has overruled' });
    } else if (kind === 'd') {
      if (now[0] > was[0]) out.push({ k: 'new', t: `${plural(now[0] - was[0], 'more case')}${now[2] && (!was[2] || now[2][0] !== was[2][0]) ? `, newest ${now[2][1]} (${now[2][2]})` : ''}`, href: now[2] && `#/case/${now[2][0]}` });
      if (now[1] > was[1]) out.push({ k: 'new', t: `${plural(now[1] - was[1], 'more article')}${now[3] && (!was[3] || now[3][0] !== was[3][0]) ? `, newest “${now[3][1]}”` : ''}`, href: now[3] && `#/article/${now[3][0]}` });
      if (was[4] && now[4] && was[4] !== now[4]) out.push({ k: 'new', t: 'Its governing texts were revised' });
    } else if (kind === 's') {
      if (now[0] > was[0]) out.push({ k: 'new', t: `${plural(now[0] - was[0], 'more Supreme Court case')}${now[1] && (!was[1] || now[1][0] !== was[1][0]) ? `, newest ${now[1][1]} (${now[1][2]})` : ''}`, href: now[1] && `#/case/${now[1][0]}` });
    } else if (kind === 'r') {
      // [latest effective date, latest published date, change dates since 2017]
      if (now[1] > was[1] || now[2] > was[2]) {
        const soon = now[0] > new Date().toISOString().slice(0, 10);
        const n = Math.max(1, now[2] - was[2]);
        out.push({ k: 'new', t: `${n > 1 ? plural(n, 'new change') + ' in the eCFR' : 'Changed in the eCFR'}; ${soon ? 'the latest takes effect' : 'latest effective'} ${day(now[0] + 'T12:00:00')}`, href: `#/code/cfr/${k.slice(2)}/history` });
      }
    } else if (kind === 'j') {
      // [nMajority, nDissents, newestCaseId, newestCaseName, newestCaseYear]
      if (now[0] > was[0]) out.push({ k: 'new', t: `${plural(now[0] - was[0], 'more opinion')} for the Court${now[2] && now[2] !== was[2] ? `, newest ${now[3]} (${now[4]})` : ''}`, href: now[2] && `#/case/${now[2]}` });
      if (now[1] > was[1]) out.push({ k: 'new', t: `${plural(now[1] - was[1], 'more dissent')}` });
    } else if (kind === 'k') {
      // [nCases, nArticles, newestCase, newestArticle]
      if (now[0] > was[0]) out.push({ k: 'new', t: `${plural(now[0] - was[0], 'more case')}${now[2] && (!was[2] || now[2][0] !== was[2][0]) ? `, newest ${now[2][1]} (${now[2][2]})` : ''}`, href: now[2] && `#/case/${now[2][0]}` });
      if (now[1] > was[1]) out.push({ k: 'new', t: `${plural(now[1] - was[1], 'more article')}${now[3] && (!was[3] || now[3][0] !== was[3][0]) ? `, newest “${now[3][1]}”` : ''}`, href: now[3] && `#/article/${now[3][0]}` });
    } else if (kind === 'i') {
      // [nStatesClassified, nCircuitDecisions, newestDate]
      if (now[0] !== was[0]) out.push({ k: 'new', t: `State classifications updated (${fmt(was[0])} → ${fmt(now[0])})` });
      if (now[1] > was[1]) out.push({ k: 'new', t: `${plural(now[1] - was[1], 'more appeals decision')} linked` });
    } else if (kind === 'a') {
      // [nArticles, totalCites, newestArticleId, newestArticleTitle, newestArticleYear]
      if (now[0] > was[0]) out.push({ k: 'new', t: `${plural(now[0] - was[0], 'more article')}${now[2] && now[2] !== was[2] ? `, newest “${now[3]}” (${now[4]})` : ''}`, href: now[2] && `#/article/${now[2]}` });
      if (now[1] > was[1]) out.push({ k: 'new', t: `${plural(now[1] - was[1], 'more citation')} to indexed articles` });
    } else if (kind === 'p') {
      if (now[0] !== was[0]) out.push({ k: 'new', t: `Circuits on each side now ${side(now[0]).join(' to ')} (was ${side(was[0]).join(' to ')})` });
      if (now[1] > was[1]) out.push({ k: 'new', t: `${plural(now[1] - was[1], 'more decision')} note${now[1] - was[1] === 1 ? 's' : ''} the split${now[2] ? `; latest ${now[2][2]} (${COURT(now[2][1])}, ${day(now[2][0] + 'T12:00:00')})` : ''}` });
      const newIds = (a, b) => String(a || '').split(',').filter(x => x && !String(b || '').split(',').includes(x));
      if (newIds(now[4], was[4]).length) out.push({ k: 'neg', t: 'The Supreme Court agreed to hear a case on this question', href: `#/case/${newIds(now[4], was[4])[0]}` });
      if (newIds(now[3], was[3]).length) out.push({ k: 'neg', t: 'The Supreme Court decided a case that resolves it', href: `#/case/${newIds(now[3], was[3])[0]}` });
      const old = new Set(String(was[5] || '').split(' '));
      String(now[5] || '').split(' ').filter(x => x && !old.has(x)).forEach(x => {
        const [no, st] = x.split(':');
        out.push({ k: st === 'G' ? 'neg' : 'new', t: `A petition asking the Supreme Court to review a decision in it (No. ${no}) ${CERT[st] || 'changed'}` });
      });
    }
    return out;
  }
  const changeHtml = ch => ch.length ? `<ul class="lcf-changes">${ch.map(x => `<li class="lcf-ch-${x.k}">${x.href ? `<a href="${esc(x.href)}">${esc(x.t)}</a>` : esc(x.t)}</li>`).join('')}</ul>` : '';

  /* ---------------------------------------------------------------- everything followed */
  // [{key, l: label, t: followed or last seen, b: snapshot}]; cases come from app-flags.js's list
  function followed() {
    const F = read(KEY), C = read(CASES), out = [];
    for (const [k, v] of Object.entries(F)) if (k[1] === ':' && k[0] !== 'c' && KINDS[k[0]]) out.push({ key: k, l: v.l || k.slice(2), t: v.t, b: v.b });
    for (const [id, v] of Object.entries(C)) {
      const mine = F['c:' + id];
      out.push({ key: 'c:' + id, l: v.n0 || id, t: v.t, b: mine && !(v.t > mine.t) ? mine.b : undefined });
    }
    return out;
  }
  // Snapshots for cases followed (or marked seen) on the case page since this module last looked, and none for cases
  // no longer followed. Returns the list with every case snapshot filled in.
  function syncCases(list, D) {
    const F = read(KEY), C = read(CASES);
    let dirty = false;
    for (const k of Object.keys(F)) if (k.startsWith('c:') && !C[k.slice(2)]) { delete F[k]; dirty = true; }
    for (const it of list) {
      if (it.key[0] !== 'c' || it.b !== undefined) continue;
      it.b = D[it.key] || [0, 0, ''];
      F[it.key] = { t: Date.now(), b: it.b };
      dirty = true;
    }
    if (dirty) write(KEY, F);
    return list;
  }
  function withChanges() {
    const list = followed();
    if (!list.length) return Promise.resolve([]);
    return digest(list.map(it => it.key)).then(D => {
      const F = read(KEY);
      let dirty = false;
      list.forEach(it => { if (it.key[0] === 'r' && !it.b && D[it.key] && F[it.key]) { it.b = F[it.key].b = D[it.key]; dirty = true; } });
      if (dirty) write(KEY, F);
      return syncCases(list, D).map(it => Object.assign(it, { now: D[it.key], ch: changes(it.key, it.b, D[it.key]) }));
    });
  }
  function setSeen(keys, D) {
    const F = read(KEY);
    keys.forEach(k => { const v = F[k] || {}; v.b = k[0] === 'q' ? Object.assign({}, v.b, { fresh: [] }) : D[k] || (k[0] === 'c' ? [0, 0, ''] : null); v.t = Date.now(); F[k] = v; });
    return write(KEY, F);
  }

  /* ---------------------------------------------------------------- the follow button (doctrines, statutes, splits) */
  // anchor: the element the box goes after; kind: 'd', 's' or 'p'; label: the name to show in lists
  function mount(anchor, kind, id, label) {
    if (!anchor || !anchor.isConnected || !KINDS[kind]) return;
    const key = kind + ':' + id, K = KINDS[kind];
    let box = anchor.parentNode.querySelector(`.lfw-box[data-key="${CSS.escape(key)}"]`);
    if (!box) { box = document.createElement('div'); box.className = 'lcf-follow lfw-box'; box.dataset.key = key; anchor.insertAdjacentElement('afterend', box); }
    const draw = D => {
      const F = read(KEY), it = F[key], now = D[key];
      const ch = it ? changes(key, it.b, now) : [];
      const n = Object.keys(F).filter(k => !k.startsWith('c:')).length + Object.keys(read(CASES)).length;
      const feed = K.feed && window.FEEDS && window.FEEDS.feeds.some(f => f.id === K.feed(id)) ? K.feed(id) : '';
      box.innerHTML = (it
        ? `<button type="button" class="btn btn-ghost btn-sm" data-lfw="off" aria-pressed="true" title="Stop following this ${K.one}">Following</button>
           ${ch.length ? `<span class="lcf-follow-new">Since you last looked (${esc(day(it.t))}):</span>${changeHtml(ch)}<button type="button" class="btn btn-ghost btn-sm" data-lfw="seen">Mark as seen</button>`
             : `<span class="muted-line lcf-follow-note">No change since you ${it.s ? 'last looked' : 'followed it'}.</span>`}`
        : `<button type="button" class="btn btn-ghost btn-sm" data-lfw="on" aria-pressed="false" title="Keep a note of this ${K.one} in this browser and show what changes on your next visits">Follow this ${K.one}</button>`)
        + (feed ? `<a class="lfw-feed" href="feeds/${esc(feed)}.xml" title="Follow it in a feed reader instead: no account or email">Feed</a>` : '')
        + `<a class="lcf-follow-all" href="#/following">Following${n ? ` (${n})` : ''}</a>`;
      box.querySelectorAll('[data-lfw]').forEach(b => b.addEventListener('click', () => {
        const G = read(KEY), act = b.dataset.lfw;
        if (act === 'off') delete G[key];
        else G[key] = { l: label || id, t: Date.now(), b: now || null, s: act === 'seen' ? 1 : 0 };
        if (!write(KEY, G)) { b.textContent = 'This browser’s storage is full or blocked'; return; }
        draw(D); check(true);
        box.querySelector('[data-lfw]')?.focus();
      }));
    };
    Promise.all([digest([key]), loadFeeds()]).then(([D]) => { if (box.isConnected) draw(D); })
      .catch(() => { box.innerHTML = '<span class="muted-line lcf-follow-note">Following isn’t available right now. Reload to try again.</span>'; });
  }
  // split pages are drawn by app-circuits.js; wait for the page, then add the box under its status row
  function watchSplit(id) {
    const want = location.hash, app = document.getElementById('app');
    const tryMount = () => {
      if (location.hash !== want) return true;
      const row = app.querySelector('.sp-detail .sp-row-top');
      if (!row) return false;
      const h = app.querySelector('.sp-detail h1');
      mount(row, 'p', id, h ? h.textContent.trim() : id);
      return true;
    };
    if (tryMount()) return;
    const mo = new MutationObserver(() => { if (tryMount()) mo.disconnect(); });
    mo.observe(app, { childList: true, subtree: true });
    setTimeout(() => mo.disconnect(), 20000);
  }

  /* ---------------------------------------------------------------- the visit check and notice */
  let checking = null;
  function check(quiet) {
    if (checking) return checking;
    checking = withChanges().then(rows => {
      const changed = rows.filter(r => r.ch.length);
      const cnt = document.getElementById('follow-count'), dot = document.getElementById('follow-indicator');
      if (cnt) cnt.textContent = rows.length ? fmt(rows.length) : '';
      if (dot) dot.hidden = !changed.length;
      let shown = false;
      try { shown = !!sessionStorage.getItem(NOTICE); } catch (e) {}
      if (!quiet && changed.length && !shown && !/^#\/following/.test(location.hash)) notice(changed);
      if (!changed.length) document.getElementById('lfw-notice')?.remove();
      if (!quiet) searches(3);
      return rows;
    }).catch(() => []).finally(() => { checking = null; });
    return checking;
  }
  // followed searches run again once a newer index is out: a few on a visit (none on a data-saving connection), all of them on #/following
  const searches = max => Object.keys(read(KEY)).some(k => k.startsWith('q:')) && window.LexCore && !(max < 9 && navigator.connection?.saveData)
    ? new Promise(res => (window.requestIdleCallback || setTimeout)(res)).then(() => window.LexCore.loadScriptOnce('app-follow-search.js')).then(() => window.LexFollowSearch.update(max))
      .then(r => { if (r.changed && max < 9) setTimeout(() => check(), 0); return r; }).catch(() => ({ failed: 1 })) : Promise.resolve({});
  function notice(changed) {
    try { sessionStorage.setItem(NOTICE, '1'); } catch (e) {}
    document.getElementById('lfw-notice')?.remove();
    const names = changed.slice(0, 3).map(r => `<a href="${esc(KINDS[r.key[0]].href(r.key.slice(2)))}">${esc(r.l)}</a>`).join(', ') + (changed.length > 3 ? ` and ${fmt(changed.length - 3)} more` : '');
    const el = document.createElement('aside');
    el.id = 'lfw-notice'; el.className = 'lfw-notice'; el.setAttribute('role', 'status');
    el.innerHTML = `<p><b>Since you last looked</b>, ${changed.length === 1 ? 'something you follow has' : `${fmt(changed.length)} things you follow have`} changed: ${names}.</p>
      <p class="lfw-notice-acts"><a class="btn btn-primary btn-sm" href="#/following">See what changed</a><button type="button" class="btn btn-ghost btn-sm" data-lfw-close>Close</button></p>`;
    el.querySelector('[data-lfw-close]').addEventListener('click', () => el.remove());
    el.addEventListener('click', e => { if (e.target.closest('a')) el.remove(); });
    document.body.appendChild(el);
  }

  /* ---------------------------------------------------------------- #/following (app-flags.js draws the cases) */
  function section(host, again) {
    if (!host) return;
    withChanges().then(rows => {
      if (!host.isConnected) return;
      const D = window.FOLLOW || {};
      const others = rows.filter(r => r.key[0] !== 'c').sort((a, b) => b.ch.length - a.ch.length || a.key[0].localeCompare(b.key[0]) || String(a.l).localeCompare(String(b.l)));
      // the case list above already shows Supreme Court changes; add only what it doesn't say
      const caseNews = rows.filter(r => r.key[0] === 'c').map(r => Object.assign({}, r, { ch: r.ch.filter(x => x.cc) })).filter(r => r.ch.length);
      const nCh = others.filter(r => r.ch.length).length + caseNews.length;
      const groups = [['d', 'Doctrines'], ['j', 'Justices'], ['k', 'Clauses'], ['a', 'Authors'], ['s', 'Statutes'], ['i', 'State issues'], ['r', 'Regulations'], ['p', 'Circuit splits'], ['q', 'Searches of opinions']];
      const row = r => {
        const K = KINDS[r.key[0]], id = r.key.slice(2);
        const feed = K.feed && window.FEEDS && window.FEEDS.feeds.some(f => f.id === K.feed(id)) ? K.feed(id) : '';
        return `<li><a class="t" href="${esc(K.href(id))}">${esc(r.l)}</a><div class="m">followed since ${esc(day(r.t))}${feed ? ` · <a href="feeds/${esc(feed)}.xml">feed</a>` : ''}
          <button type="button" class="lcf-x" data-lfw-x="${esc(r.key)}" aria-label="Stop following ${esc(r.l)}" title="Stop following">×</button></div>${changeHtml(r.ch)}${r.key[0] === 'q' ? found(r) : ''}</li>`;
      };
      // the new decisions of a followed search, newest first
      const found = r => {
        const L = r.b && r.b.fresh || [], item = f => `<li><a class="t" href="${esc(f[0])}">${esc(f[1])}</a><div class="m">${esc(f[2])}</div>${f[3] ? `<p class="lfw-snip">${f[3]}</p>` : ''}</li>`;
        return !L.length ? '' : `<ul class="mini-list lfw-found">${L.slice(0, 5).map(item).join('')}</ul>${L.length > 5 ? `<details class="lfw-more"><summary>${fmt(L.length - 5)} more</summary><ul class="mini-list lfw-found">${L.slice(5).map(item).join('')}</ul></details>` : ''}
          <button type="button" class="btn btn-ghost btn-sm" data-lfw-seen="${esc(r.key)}">Mark as seen</button>`;
      };
      host.innerHTML = `<section class="lfw-section">
        ${caseNews.length ? `<h2>Courts of appeals news for followed cases</h2><ul class="mini-list lcf-following">${caseNews.map(r => `<li><a class="t" href="${esc(KINDS.c.href(r.key.slice(2)))}">${esc(r.l)}</a>${changeHtml(r.ch)}</li>`).join('')}</ul>` : ''}
        ${groups.map(([k, h]) => { const rs = others.filter(r => r.key[0] === k); return rs.length ? `<h2>${h}</h2><ul class="mini-list lcf-following">${rs.map(row).join('')}</ul>` : ''; }).join('')}
        ${others.length || caseNews.length ? `<div class="toolbar"><div class="count"><b>${fmt(others.length)}</b> item${others.length === 1 ? '' : 's'} followed · <b>${fmt(nCh)}</b> with changes</div>
          ${nCh ? '<button type="button" class="btn btn-ghost btn-sm" id="lfw-seen-all">Mark these as seen</button>' : ''}</div>` : ''}
        <p class="attrib">${others.length ? '' : 'You can also follow a doctrine, a justice, a constitutional clause, an author, a major federal statute, a state-survey issue, a part of the Code of Federal Regulations, a circuit split or a search of the opinions from the “Follow” button on its page. '}Changes are worked out from the site’s data (cases and articles in each doctrine, cases on each statute, the circuits on each side of a split, decisions noting it and petitions to the Supreme Court, courts of appeals decisions citing followed cases, and the eCFR's record of changes to followed regulations; change detection for justices, clauses, state issues and authors starts once the follow digest is rebuilt), compared with what it held when you followed each one or last marked it seen. Nothing is sent anywhere. For alerts outside the site, use the <a href="#/data">feeds</a>.</p>
      </section>`;
      host.querySelectorAll('[data-lfw-x]').forEach(b => b.addEventListener('click', () => { const G = read(KEY); delete G[b.dataset.lfwX]; write(KEY, G); section(host); check(true); }));
      host.querySelectorAll('[data-lfw-seen]').forEach(b => b.addEventListener('click', () => { setSeen([b.dataset.lfwSeen], D); section(host, 1); check(true); }));
      const all = host.querySelector('#lfw-seen-all');
      if (all) all.addEventListener('click', () => { setSeen([...others, ...caseNews].filter(r => r.ch.length).map(r => r.key), D); section(host); check(true); });
      check(true);
      if (!again) searches(99).then(r => {
        if (!host.isConnected) return;
        if (r.changed) section(host, 1);
        else if (r.failed) host.querySelector('.lfw-section .attrib')?.insertAdjacentHTML('beforebegin', '<p class="muted-line" role="status">Some followed searches couldn’t be checked. Reload to try again.</p>');
      });
    }).catch(() => { if (host.isConnected) host.innerHTML = '<p class="muted-line">Couldn’t check what you follow. Reload to try again.</p>'; });
  }

  /* ---------------------------------------------------------------- feeds for saved searches */
  let feedsP = null;
  function loadFeeds() {
    if (window.FEEDS) return Promise.resolve(window.FEEDS);
    return feedsP || (feedsP = new Promise(res => {
      const s = document.createElement('script'); s.src = window.lcUrl(`data/feeds.js`);
      s.onload = () => res(window.FEEDS); s.onerror = () => { feedsP = null; res(null); };
      document.body.appendChild(s);
    }));
  }
  // the feed that carries exactly a saved search's matches, if there is one: no words, at most one topic, journal or clause
  function feedFor(hash) {
    const p = new URLSearchParams(String(hash || '').split('?')[1] || '');
    for (const k of ['sort', 'page', 'unread', 'type']) p.delete(k);
    const keys = [...new Set(p.keys())].filter(k => p.get(k));
    if (!keys.length) return 'new-articles';
    if (keys.length !== 1) return '';
    const v = p.get(keys[0]) || '';
    if (keys[0] === 'topic') return 'topic-' + v;
    if (keys[0] === 'j' && !v.includes(',')) return 'journal-' + v;
    if (keys[0] === 'clause') return 'clause-' + v;
    return '';
  }
  function searchFeeds(host, searches) {
    if (!host || !host.isConnected || !searches.length) return;
    loadFeeds().then(F => {
      if (!F || !host.isConnected || host.querySelector('.lfw-ssfeeds')) return;
      const ids = new Set(F.feeds.map(f => f.id));
      const rows = searches.map(s => [s, feedFor(s.h)]).filter(([, f]) => f && ids.has(f));
      const p = document.createElement('p');
      p.className = 'muted-line lfw-ssfeeds';
      p.innerHTML = rows.length
        ? `Follow by feed, with no account or email: ${rows.map(([s, f]) => `<a href="feeds/${esc(f)}.xml" title="Paste this address into a feed reader">${esc(s.t || 'All articles')}</a>`).join(' · ')}.${rows.length < searches.length ? ' Searches with words or more than one filter have no feed.' : ''}`
        : 'Feeds exist for searches on one topic, journal or clause; your saved searches use words or several filters, so they have no feed.';
      host.appendChild(p);
    });
  }

  window.LexFollow = { mount, watchSplit, check, section, feedFor, searchFeeds, shardOf, changes };
  addEventListener('storage', e => { if (e.key === null || e.key === KEY || e.key === CASES) check(true); });
})();
