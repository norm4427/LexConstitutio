/* Alerts keep exact article memberships across site versions. Each result set shares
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
