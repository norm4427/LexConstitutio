/* Supreme Court opinion search. The manifest maps global token positions to the
   reader's original paragraphs. Only load postings for the requested words and
   fetch case text for visible snippets. See scripts/build_opinion_search.py. */
(function () {
  'use strict';
  const { app, esc, fmt, fmtDate, hashFor, loadData, loadScriptOnce, scotusTabs } = window.LexCore;
  const PAGE = 10, PATH = 'scotus/opinions';
  const kinds = { majority: 'Opinion of the Court', concurrence: 'Concurrence', dissent: 'Dissent',
    part: 'Concurrence and dissent in part', other: 'Other opinion' };
  const fold = s => s.replace(/ſ/g, 's').replace(/[Ææ]/g, 'ae').replace(/[Œœ]/g, 'oe').replace(/[’‘]/g, "'")
    .normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const token = /[a-z0-9]+(?:'[a-z]+)*/g;
  const words = s => fold(s).match(token) || [];

  // A clause is a word or phrase, optionally paired with another via NEAR/n.
  // All clauses must match in the same paragraph. NEAR/1 means adjacent, either order.
  function parse(q) {
    const parts = [], terms = new Set();
    let pending = 0, length = 0;
    const fail = () => { throw Error('Use NEAR/1 through NEAR/100 between two words or quoted phrases.'); };
    const input = q.replace(/[“”]/g, '"');
    if ((input.match(/"/g) || []).length % 2) throw Error('Close the quotation marks around the phrase.');
    for (const [s] of input.matchAll(/"[^"]*"|[^\s"]+/g)) {
      if (/^near(?:\/|$)/i.test(s)) {
        if (pending || !parts.length || parts.at(-1).b || !/^near\/([1-9]\d?|100)$/i.test(s)) fail();
        pending = Number(s.slice(5));
        continue;
      }
      const a = words(s);
      if (!a.length) throw Error('Enter a word or a phrase between quotation marks.');
      length += a.length;
      if (length > 16) throw Error('Search for up to 16 words at a time.');
      a.forEach(w => terms.add(w));
      if (pending) {
        Object.assign(parts.at(-1), { b: a, near: pending });
        pending = 0;
      } else parts.push({ a });
    }
    if (pending) fail();
    if (!length) throw Error('Enter a word or phrase.');
    return { parts, terms: [...terms] };
  }

  // Prefix sum of the posting deltas. Lengths use an extra zero for paragraph 0.
  function decode(s, lengths = false) {
    const raw = atob(s), out = new Uint32Array(raw.length + Number(lengths));
    let p = 0, n = Number(lengths), shift = 0;
    for (let i = 0; i < raw.length; i++) {
      const b = raw.charCodeAt(i);
      p += (b & 127) << shift;
      if (b & 128) shift += 7;
      else { out[n++] = p; shift = 0; }
    }
    return out.subarray(0, n);
  }

  function shardOf(meta, w) {
    if (Object.hasOwn(meta.top, w)) return meta.top[w];
    let h = 0;
    for (const c of w) h = (Math.imul(h, 31) + c.charCodeAt(0)) >>> 0;
    return 'h' + (h % meta.nshard);
  }

  // Script tags work with the same cross-origin R2 setup as the opinion reader.
  // Evict unused shard contents and cap decoded positions across repeated searches.
  const pending = new Map(), cache = new Map();
  let cacheBytes = 0;
  function loadShard(meta, key) {
    if (!pending.has(key)) {
      window.OP_POSTS ||= {};
      const s = document.createElement('script');
      const promise = new Promise((resolve, reject) => {
        s.onload = () => window.OP_POSTS[key] ? resolve(window.OP_POSTS[key]) : reject(Error('Invalid search data.'));
        s.onerror = () => reject(Error('Couldn’t load the word index. Check your connection and try again.'));
        s.src = meta.base + key + '.js';
        document.head.appendChild(s);
      }).finally(() => { delete window.OP_POSTS[key]; pending.delete(key); s.remove(); });
      pending.set(key, promise);
    }
    return pending.get(key);
  }
  async function positions(meta, word) {
    if (cache.has(word)) return cache.get(word);
    const shard = await loadShard(meta, shardOf(meta, word));
    if (cache.has(word)) return cache.get(word);
    const arr = decode(Object.hasOwn(shard, word) ? shard[word] : '');
    cache.set(word, arr);
    cacheBytes += arr.buffer.byteLength;
    while (cacheBytes > 24 * 1024 * 1024 || cache.size > 80) {
      const key = cache.keys().next().value;
      cacheBytes -= cache.get(key).buffer.byteLength;
      cache.delete(key);
    }
    return arr;
  }

  function lower(list, pos) {
    let lo = 0, hi = list.length;
    while (lo < hi) {
      const mid = (lo + hi) >>> 1;
      if (list[mid] < pos) lo = mid + 1;
      else hi = mid;
    }
    return lo;
  }

  // All ranges here are half open. Use the least common word as the phrase anchor.
  function occurrences(phrase, postings, start, end) {
    const lists = phrase.map(w => postings.get(w));
    let anchor = 0;
    for (let i = 1; i < lists.length; i++) if (lists[i].length < lists[anchor].length) anchor = i;
    const base = lists[anchor], hits = [];
    for (let i = lower(base, start + anchor); i < base.length; i++) {
      const p = base[i] - anchor;
      if (p + lists.length > end) break;
      if (lists.every((list, j) => j === anchor || list[lower(list, p + j)] === p + j)) hits.push([p, p + lists.length]);
    }
    return hits;
  }
  function match(query, postings, start, end) {
    const marks = [];
    for (const { a, b, near } of query.parts) {
      const left = occurrences(a, postings, start, end);
      if (!left.length) return null;
      if (!b) { marks.push(left[0]); continue; }
      const right = occurrences(b, postings, start, end);
      function ordered(first, second) {
        let j = 0;
        for (const l of first) {
          while (j < second.length && second[j][0] < l[1]) j++;
          if (j === second.length) break;
          if (second[j][0] - l[1] < near) return [l, second[j]];
        }
      }
      const pair = ordered(left, right) || ordered(right, left);
      if (!pair) return null;
      marks.push(...pair);
    }
    return marks.sort((l, r) => l[0] - r[0]);
  }

  function prepare(meta) {
    const ops = [];
    for (const row of meta.cases) row[4].forEach(([start, kind, author], oi) => {
      ops.push({ row, start, kind, author, oi });
    });
    return { ops, starts: decode(meta.lengths, true) };
  }
  function dateBound(value, upper) {
    if (!value) return '';
    if (/^\d{4}$/.test(value)) return value + (upper ? '-12-31' : '-01-01');
    const d = new Date(value + 'T00:00:00Z');
    if (!/^\d{4}-\d\d-\d\d$/.test(value) || isNaN(d) || d.toISOString().slice(0, 10) !== value) {
      throw Error('Enter a year or a date in YYYY-MM-DD format.');
    }
    return value;
  }
  function filterFor({ from, to, author, kind }) {
    const a = dateBound(from, false), b = dateBound(to, true);
    if (a && b && a > b) throw Error('The start date must come before or on the end date.');
    const by = words(author);
    if (author && !by.length) throw Error('Enter a justice’s name.');
    return op => {
      const date = op.row[3];
      if ((a && dateBound(date, false) < a) || (b && dateBound(date, true) > b)) return false;
      if (kind && op.kind !== kind) return false;
      if (!by.length) return true;
      const name = words(op.author);
      return by.every(w => name.includes(w));
    };
  }

  // Walk the rarest term once. Only test paragraphs containing it. Count all
  // matching paragraphs but retain only the current page's references.
  function search({ ops, starts }, query, postings, accept, page) {
    const rare = [...postings.values()].sort((a, b) => a.length - b.length)[0];
    let p = 0, n = 0, total = 0, prev, allowed;
    const rows = [];
    for (let i = 0; i < rare.length; i++) {
      const pos = rare[i];
      while (starts[p + 1] <= pos) p++;
      while (i + 1 < rare.length && rare[i + 1] < starts[p + 1]) i++;
      while (n + 1 < ops.length && ops[n + 1].start <= p) n++;
      const op = ops[n];
      if (prev !== op) { prev = op; allowed = accept(op); }
      if (!allowed) continue;
      if ((query.terms.length > 1 || query.parts[0].a.length > 1 || query.parts[0].b) &&
          !match(query, postings, starts[p], starts[p + 1])) continue;
      if (Math.floor(total++ / PAGE) === page - 1) rows.push({ op, pi: p - op.start });
    }
    return { total, rows };
  }

  // Recheck each displayed hit in the actual reader text. Keep original offsets,
  // including punctuation, accents and ligatures, for highlights and links.
  function excerpt(text, query) {
    const spans = [], postings = new Map(query.terms.map(w => [w, []]));
    for (const m of text.matchAll(/[\p{L}\p{M}\p{N}]+(?:['’‘][\p{L}\p{M}]+)*/gu)) {
      for (const w of words(m[0])) {
        postings.get(w)?.push(spans.length);
        spans.push([m.index, m.index + m[0].length]);
      }
    }
    const found = match(query, postings, 0, spans.length);
    if (!found) return null;
    const ranges = [], windows = [];
    function merge(list, start, end) {
      const last = list.at(-1);
      if (!last || last[1] < start) list.push([start, end]);
      else last[1] = Math.max(last[1], end);
    }
    for (const [a, b] of found) {
      merge(ranges, spans[a][0], spans[b - 1][1]);
      merge(windows, a < 11 ? 0 : spans[a - 10][0], b + 14 >= spans.length ? text.length : spans[b + 13][1]);
    }
    const html = windows.map(([a, b]) => {
      let result = '', cursor = a;
      for (const [l, r] of ranges) if (l >= a && r <= b) {
        result += esc(text.slice(cursor, l)) + '<mark>' + esc(text.slice(l, r)) + '</mark>';
        cursor = r;
      }
      return result + esc(text.slice(cursor, b));
    }).join(' … ');
    const first = ranges[0][0], end = ranges.at(-1)[1];
    const quote = end - first <= 400 ? text.slice(first, end) : text.slice(...ranges[0]);
    return { html: (windows[0][0] ? '… ' : '') + html + (windows.at(-1)[1] < text.length ? ' …' : ''),
      quote, context: text.slice(...windows[0]) };
  }

  function locate(op, pi) {
    if (pi < op.p.length) return { text: op.p[pi][0], para: pi };
    pi -= op.p.length;
    for (let i = 0; i < op.fn.length; i++) {
      const [label, paras] = op.fn[i];
      if (pi < paras.length) return { text: paras[pi][0], note: i + '.' + pi, label };
      pi -= paras.length;
    }
  }

  async function snippet(box, { op: { row, oi, kind }, pi }, query, ix) {
    const id = row[0];
    try {
      if (!window.OPINIONS?.[id]) {
        const base = ix.ids.includes(id) ? 'data/op/' : ix.base;
        await loadScriptOnce(base + id.replace('/', '_') + '.js');
      }
      if (!box.isConnected) return;
      const data = window.OPINIONS[id], op = data.ops[oi];
      const passage = op?.k === kind && locate(op, pi);
      const snip = passage && excerpt(passage.text, query);
      if (!snip) {
        box.textContent = 'The source text has changed. Open the case to check this result.';
        return;
      }
      let href = hashFor('case/' + id, { tab: 'opinion', op: oi, para: passage.para, opnote: passage.note && oi + '.' + passage.note });
      // Prefer the reader's stable, verified quotation link. Add surrounding
      // context when a short search term appears multiple times.
      if (!passage.note && window.LC_OPINION?.verify) {
        for (const quote of new Set([snip.quote, snip.context])) {
          const hit = await window.LC_OPINION.verify(id, quote, { loadData, loadScriptOnce });
          if (hit.href) { href = hit.href; break; }
        }
      }
      box.innerHTML = `<a href="${esc(href)}" class="os-excerpt"><span>${snip.html}</span>
        <small>${passage.note ? 'Open footnote ' + esc(passage.label) : 'Open in opinion'} →</small></a>`;
      box.closest('article').querySelector('h3 a').href = href;
    } catch {
      box.textContent = 'Couldn’t load this passage. ';
      const retry = document.createElement('button');
      retry.className = 'btn btn-sm btn-ghost';
      retry.textContent = 'Try again';
      retry.onclick = () => { retry.disabled = true; snippet(box, { op: { row, oi, kind }, pi }, query, ix); };
      box.appendChild(retry);
    }
  }

  let index;
  function showFootnote(ref) {
    const m = /^(\d+)\.(\d+)\.(\d+)$/.exec(ref);
    if (!m) return;
    const note = app.querySelector(`.op-sec:not([hidden]) #op${m[1]}-n${m[2]}`);
    const paragraph = note?.querySelectorAll(':scope > span')[Number(m[3])];
    if (!paragraph) return;
    note.closest('details').open = true;
    paragraph.scrollIntoView({ block: 'center' });
    paragraph.classList.add('op-flash');
    setTimeout(() => paragraph.classList.remove('op-flash'), 2500);
  }

  function view(params) {
    if (!document.getElementById('os-css')) {
      const css = document.createElement('link');
      css.id = 'os-css'; css.rel = 'stylesheet'; css.href = 'styles-opinion-search.css?v=' + (window.LC_VER || '');
      document.head.appendChild(css);
    }
    const st = Object.fromEntries(['q', 'kind', 'author', 'from', 'to'].map(k => [k, (params.get(k) || '').trim()]));
    const page = Math.max(1, parseInt(params.get('page'), 10) || 1);
    const examples = ['"equal protection"', 'speech NEAR/8 abridging', '"strict scrutiny" interest'];
    const link = values => esc(hashFor(PATH, values));
    app.innerHTML = `<div class="fade-in">
      <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><span>Opinion search</span></div>
        <h1>Search Supreme Court opinions</h1>
        <p id="os-scope">Search opinion text and footnotes in the site’s reader.</p>${scotusTabs('opinions')}</div>
      <div class="os-main">
        <form id="os-form" role="search" aria-label="Opinion text">
          <div class="os-query"><input class="input" name="q" aria-label="Words or phrases" aria-describedby="os-help" type="search" required maxlength="300"
            value="${esc(st.q)}" placeholder="Words or a quoted phrase"><button class="btn btn-primary">Search</button></div>
          <p id="os-help">All words must appear in one paragraph. Use quotes for a phrase or NEAR/5 for words up to five positions apart in either order.</p>
          <div class="os-filters"><label>Opinion type<select name="kind" class="select"><option value="">All opinions</option>
            ${Object.entries(kinds).map(([value, label]) => `<option value="${value}"${st.kind === value ? ' selected' : ''}>${label}</option>`).join('')}</select></label>
            <label>Author<input class="input" name="author" placeholder="Justice’s name" value="${esc(st.author)}"></label>
            ${['from', 'to'].map(k => `<label>Decided ${k}<input class="input" name="${k}" placeholder="YYYY or YYYY-MM-DD" value="${esc(st[k])}"></label>`).join('')}
          </div>
          <div class="os-examples">Try ${examples.map(q => `<a class="chip" href="${link({ q })}">${esc(q)}</a>`).join('')}<a class="os-clear" href="#/${PATH}">Clear all</a></div>
        </form>
        <div id="os-results"></div>
        <p class="os-source">Opinion text from Harvard Law School Library’s Caselaw Access Project and the Supreme Court’s preliminary prints. Case information from Oyez and the Supreme Court Database. Author names and opinion types follow the reader. Scans may contain errors.</p>
      </div></div>`;
    const form = app.querySelector('#os-form'), out = app.querySelector('#os-results'), scope = app.querySelector('#os-scope');
    form.onsubmit = e => {
      e.preventDefault();
      const target = hashFor(PATH, Object.fromEntries([...new FormData(form)].map(([k, v]) => [k, v.trim()])));
      if (location.hash === target) view(new URLSearchParams(target.split('?')[1]));
      else location.hash = target;
    };
    async function run() {
      const query = st.q ? parse(st.q) : null;
      const accept = filterFor(st);
      if (query) out.innerHTML = '<p role="status"><span class="spinner sm"></span> Searching opinions…</p>';
      const meta = await loadData('op-search/index', 'OP_SEARCH');
      if (!out.isConnected) return;
      index ||= prepare(meta);
      scope.textContent = `Search ${fmt(index.ops.length)} opinions and their footnotes in ${fmt(meta.cases.length)} cases with reader text.`;
      if (!query) return;
      const [lists, ix] = await Promise.all([Promise.all(query.terms.map(w => positions(meta, w))), loadData('op-index', 'OPINION_INDEX')]);
      if (!out.isConnected) return;
      const postings = new Map(query.terms.map((w, i) => [w, lists[i]]));
      const { total, rows } = search(index, query, postings, accept, page);
      const pages = Math.ceil(total / PAGE);
      if (!total) {
        out.innerHTML = '<p role="status">No matching paragraphs. Try fewer words, a wider date range or a different author.</p>';
        return;
      }
      if (page > pages) { location.replace(hashFor(PATH, { ...st, page: pages })); return; }
      const pager = pages > 1 ? `<nav class="os-pages" aria-label="Result pages">
        ${page > 1 ? `<a class="btn btn-ghost btn-sm" href="${link({ ...st, page: page - 1 })}">← Previous</a>` : ''}
        <span>Page ${fmt(page)} of ${fmt(pages)}</span>
        ${page < pages ? `<a class="btn btn-ghost btn-sm" href="${link({ ...st, page: page + 1 })}">Next →</a>` : ''}</nav>` : '';
      out.innerHTML = `<div class="toolbar"><div class="count" role="status"><b>${fmt(total)}</b> matching paragraph${total === 1 ? '' : 's'} · Newest first</div></div>
        <div class="cards">${rows.map(({ op: { row: [id, name, cite, date], oi, kind, author } }) => `<article class="card">
          <div class="card-meta"><span class="jn">${esc(kinds[kind] || 'Opinion')}</span>${author ? `<span>${esc(author)}</span>` : ''}
            <span>${esc(date.length === 4 ? date : fmtDate(date))}</span><span>${esc(cite)}</span></div>
          <h3><a href="${linkCase(id, oi)}">${esc(name)}</a></h3><div class="os-passage">Loading passage…</div></article>`).join('')}</div>${pager}`;
      out.querySelectorAll('.os-passage').forEach((box, i) => snippet(box, rows[i], query, ix));
    }
    run().catch(error => {
      if (out.isConnected) out.innerHTML = `<p role="alert">${esc(error.message)} Please try again.</p>`;
    });
  }
  const linkCase = (id, oi) => esc(hashFor('case/' + id, { tab: 'opinion', op: oi }));
  window.LexOpinionSearch = { view, showFootnote };
})();
