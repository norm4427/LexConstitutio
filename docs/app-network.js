/* Citation network (scripts: none; uses data/citator/*.js, data/precedents/*.js, data/case_impact.js, data/overruled.js).
   A small force-directed graph, written for this site (no library): the case you pick sits among the cases it cites (older, left)
   and the cases that cite it (newer, right), one or two hops out. Colour = computed treatment flag from app-citator.js,
   size = later Supreme Court citations (CASE_IMPACT), position across = decision year.
   Hooks: app.js calls LexNetwork.mountCase(el, c, caseById) for the case-page "Network" tab and LexNetwork.view(app, id) for #/network. */
(function () {
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n).toLocaleString('en-US');
  const scripts = {};
  const loadScript = src => scripts[src] || (scripts[src] = new Promise((res, rej) => {
    const s = document.createElement('script'); s.src = src; s.onload = () => res(); s.onerror = () => { delete scripts[src]; rej(new Error('load ' + src)); };
    document.body.appendChild(s);
  }));
  const data = (name, glob) => window[glob] ? Promise.resolve(window[glob]) : loadScript(window.lcUrl(`data/${name}.js`)).then(() => window[glob]);
  const yearOf = c => parseInt(String(c.y || '').slice(0, 4), 10) || 0;
  const COL = { r: '#b3261e', o: '#d9730d', y: '#c9a400', g: '#2e7d32', '': '#8a8f99' };
  const LAB = { r: 'Overruled', o: 'Limited', y: 'Questioned', g: 'Cited positively', '': 'No treatment flag' };
  const ERAS = [['all', 'All eras', 0, 9999], ['a', 'Before 1900', 0, 1899], ['b', '1900–1936', 1900, 1936], ['c', '1937–1968', 1937, 1968], ['d', '1969–1999', 1969, 1999], ['e', '2000 on', 2000, 9999]];
  const files = {};
  function loadYear(kind, y) {
    const k = kind + y;
    if (files[k]) return files[k];
    const [ix, glob, dir] = kind === 'c' ? ['citator-index', 'CITATOR_INDEX', 'citator'] : ['precedents-index', 'PRECEDENTS_INDEX', 'precedents'];
    return files[k] = data(ix, glob).catch(() => []).then(list => (list || []).includes(String(y)) ? loadScript(window.lcUrl(`data/${dir}/${y}.js`)).catch(() => {}) : null);
  }
  const ctxP = () => Promise.all([window.LexCore.caseNames(), data('case_impact', 'CASE_IMPACT').catch(() => null), data('overruled', 'OVERRULED').catch(() => null)])
    .then(([S, I, O]) => ({ byId: new Map(S.cases.map(c => [c.id, c])), I, O }));

  // ---- graph data
  async function build(center, hops, phone, ctx) {
    const { byId, I, O } = ctx;
    const per1 = phone ? 9 : 16, per2 = phone ? 1 : 2, cap = phone ? 36 : 60;
    const imp = id => { const m = I && I.c[id]; return m ? m[2] : 0; };
    const rec = async c => {
      const y = yearOf(c);
      if (!y) return {};
      await Promise.all([loadYear('c', y), loadYear('p', y)]);
      return { ct: (window.CITATOR || {})[c.id] || null, pr: (window.PRECEDENTS || {})[c.id] || null };
    };
    const outs = (r, id) => ((r.pr && r.pr.c) || []).filter(x => x !== id && byId.has(x));
    const ins = (r, id) => {
      const seen = new Set(), a = [];
      const add = x => { if (x !== id && byId.has(x) && !seen.has(x)) { seen.add(x); a.push(x); } };
      ((r.ct && r.ct.l) || []).slice().sort((x, y) => y[2] - x[2]).forEach(l => add(l[0]));
      ((r.pr && r.pr.b) || []).forEach(add);
      return a;
    };
    const nodes = new Map(), edges = new Map();
    const addNode = (id, dir, hop) => {
      if (nodes.has(id)) return nodes.get(id);
      const c = byId.get(id), n = { id, c, name: c.n, y: yearOf(c), imp: imp(id), dir, hop, x: 0, y0: 0, st: '', total: 0 };
      nodes.set(id, n); return n;
    };
    const addEdge = (a, b, x) => { if (a !== b && !(edges.has(a + '>' + b) && !x)) edges.set(a + '>' + b, [a, b, !x]); };   // a cites b
    addNode(center.id, '', 0);
    const r0 = await rec(center);
    const totalOut = ((r0.pr && r0.pr.cn) || 0), totalIn = (r0.ct && r0.ct.n) || (r0.pr && r0.pr.bn) || 0;
    outs(r0, center.id).slice(0, per1).forEach(id => { addNode(id, 'c', 1); addEdge(center.id, id); });
    ins(r0, center.id).slice(0, per1).forEach(id => { addNode(id, 't', 1); addEdge(id, center.id); });
    if (hops === 2) {
      const l1 = [...nodes.values()].filter(n => n.hop === 1);
      const recs = await Promise.all(l1.map(n => rec(n.c)));
      l1.forEach((n, i) => {
        const list = n.dir === 'c' ? outs(recs[i], n.id) : ins(recs[i], n.id);
        list.filter(id => id !== center.id).slice(0, per2).forEach(id => { addNode(id, n.dir, 2); n.dir === 'c' ? addEdge(n.id, id) : addEdge(id, n.id); });
      });
      let over = nodes.size - cap;
      if (over > 0) [...nodes.values()].filter(n => n.hop === 2).sort((a, b) => a.imp - b.imp).slice(0, over).forEach(n => nodes.delete(n.id));
    }
    // status flags + extra edges between nodes already shown
    const ns = [...nodes.values()];
    await Promise.all(ns.map(n => n.y ? loadYear('c', n.y) : null));
    const pairs = (O && O.pairs) || [];
    ns.forEach(n => {
      const ct = (window.CITATOR || {})[n.id];
      n.st = ct && ct.s || ''; n.total = ct ? ct.n : 0;
      if (pairs.some(p => p.o && p.o[0] === n.id)) n.st = 'r';
      if (ct && ct.l) ct.l.forEach(l => { if (nodes.has(l[0])) addEdge(l[0], n.id, 1); });
      const pr = (window.PRECEDENTS || {})[n.id];
      if (pr && pr.c) pr.c.forEach(x => { if (nodes.has(x)) addEdge(n.id, x, 1); });
    });
    return { nodes: ns.filter(n => nodes.has(n.id)), edges: [...edges.values()].filter(e => nodes.has(e[0]) && nodes.has(e[1])), center: nodes.get(center.id), totalOut, totalIn };
  }

  const radius = n => n.hop === 0 ? 17 : Math.max(4.5, Math.min(15, 3.4 + 2 * Math.log2(1 + (n.imp || n.total || 0))));

  // ---- the view: controls, graph, info card
  function mount(host, c, ctx, opt) {
    opt = opt || {};
    const phone = window.innerWidth < 700;
    const st = { center: c, hops: 1, dir: 'all', era: 'all', sel: null };
    let G = null, vis = { nodes: [], edges: [] }, token = 0, svg = null, W = 700, H = phone ? 440 : 560, els = {};
    host.innerHTML = `<div class="nw">
      <div class="nw-controls">
        <div class="nw-g"><span>Show</span><div class="seg" data-k="dir"><button data-v="all" class="on">Both</button><button data-v="c">Cases it cites</button><button data-v="t">Cases citing it</button></div></div>
        <div class="nw-g"><span>Reach</span><div class="seg" data-k="hops"><button data-v="1" class="on">1 hop</button><button data-v="2">2 hops</button></div></div>
        <div class="nw-g"><span>Era</span><select data-k="era" aria-label="Filter by decision era">${ERAS.map(e => `<option value="${e[0]}">${e[1]}</option>`).join('')}</select></div>
      </div>
      <div class="nw-stage"><div class="nw-status" role="status"></div><svg class="nw-svg" role="group" aria-label="Citation network graph"></svg></div>
      <div class="nw-legend"><span class="nw-key"><i style="background:${COL.r}"></i>Overruled</span><span class="nw-key"><i style="background:${COL.o}"></i>Limited</span><span class="nw-key"><i style="background:${COL.y}"></i>Questioned</span><span class="nw-key"><i style="background:${COL.g}"></i>Cited positively</span><span class="nw-key"><i style="background:${COL['']}"></i>No flag</span><span class="nw-note">Size = later Supreme Court citations · older cases left, newer right · arrows point to the case being cited</span></div>
      <div class="nw-info" aria-live="polite"></div>
      <p class="attrib nw-attrib"></p></div>`;
    const q = s => host.querySelector(s);
    svg = q('.nw-svg');
    const status = q('.nw-status'), info = q('.nw-info');
    const wasOn = (k, v) => host.querySelectorAll(`[data-k="${k}"] button`).forEach(b => b.classList.toggle('on', b.dataset.v === String(v)));

    function filtered() {
      const era = ERAS.find(e => e[0] === st.era);
      let ns = G.nodes.filter(n => n.hop === 0 || ((st.dir === 'all' || n.dir === st.dir) && (!n.y || (n.y >= era[2] && n.y <= era[3]))));
      let ids = new Set(ns.map(n => n.id)), es = G.edges.filter(e => ids.has(e[0]) && ids.has(e[1]));
      // drop nodes left with no path to the centre
      const adj = new Map(); es.forEach(e => { (adj.get(e[0]) || adj.set(e[0], []).get(e[0])).push(e[1]); (adj.get(e[1]) || adj.set(e[1], []).get(e[1])).push(e[0]); });
      const seen = new Set([G.center.id]), stack = [G.center.id];
      while (stack.length) (adj.get(stack.pop()) || []).forEach(x => { if (!seen.has(x)) { seen.add(x); stack.push(x); } });
      ns = ns.filter(n => seen.has(n.id)); ids = seen;
      return { nodes: ns, edges: es.filter(e => ids.has(e[0]) && ids.has(e[1])) };
    }

    function layout(ticks) {
      const ns = vis.nodes, es = vis.edges, idx = new Map(ns.map((n, i) => [n.id, i]));
      W = Math.max(280, svg.parentNode.clientWidth || 700);
      const ys = ns.map(n => n.y).filter(Boolean), minY = Math.min(...ys, 3000), maxY = Math.max(...ys, 0), pad = 44, span = Math.max(1, maxY - minY);
      const sorted = ns.filter(n => n.y).sort((a, b) => a.y - b.y), rk = new Map(sorted.map((n, i) => [n.id, i]));
      const mix = n => { const r = sorted.length > 1 ? rk.get(n.id) / (sorted.length - 1) : 0.5, l = (n.y - minY) / span; return 0.65 * r + 0.35 * l; };   // blend of rank and true year so crowded decades spread out
      vis.map = sorted.map(n => [n.y, pad + mix(n) * (W - 2 * pad)]);
      ns.forEach((n, i) => { n.tx = n.y ? pad + mix(n) * (W - 2 * pad) : W / 2; n.r = radius(n); if (n.px == null) { n.px = n.tx + ((i * 37) % 21) - 10; n.py = H / 2 + ((i * 53) % 161) - 80; } n.vx = 0; n.vy = 0; });
      vis.minY = minY; vis.maxY = maxY; vis.pad = pad;
      const step = a => {
        for (let i = 0; i < ns.length; i++) for (let j = i + 1; j < ns.length; j++) {
          const A = ns[i], B = ns[j]; let dx = B.px - A.px, dy = B.py - A.py, d2 = dx * dx + dy * dy + 0.01, d = Math.sqrt(d2);
          const f = Math.min(40, 3600 * a / d2), ux = dx / d, uy = dy / d;
          A.vx -= ux * f; A.vy -= uy * f; B.vx += ux * f; B.vy += uy * f;
          const m = A.r + B.r + 7; if (d < m) { const p = (m - d) / d * 0.5; A.vx -= dx * p; A.vy -= dy * p; B.vx += dx * p; B.vy += dy * p; }
        }
        es.forEach(e => {
          if (!e[2]) return;
          const A = ns[idx.get(e[0])], B = ns[idx.get(e[1])]; const dx = B.px - A.px, dy = B.py - A.py, d = Math.sqrt(dx * dx + dy * dy) + 0.01;
          const L = (A.hop + B.hop > 2 ? 60 : 95) + A.r + B.r, f = (d - L) * 0.035 * a, ux = dx / d, uy = dy / d;
          A.vx += ux * f; A.vy += uy * f; B.vx -= ux * f; B.vy -= uy * f;
        });
        ns.forEach(n => {
          n.vx += (n.tx - n.px) * 0.035 * a; n.vy += (H / 2 - n.py) * (n.hop === 0 ? 0.1 : 0.006) * a;
          if (n === drag) { n.vx = 0; n.vy = 0; return; }
          n.vx *= 0.62; n.vy *= 0.62; n.px = Math.max(n.r + 6, Math.min(W - n.r - 6, n.px + n.vx)); n.py = Math.max(n.r + 6, Math.min(H - n.r - 22, n.py + n.vy));
        });
      };
      vis.step = step;
      for (let i = 0; i < ticks; i++) step(Math.max(0.04, 1 - i / ticks));
    }

    let drag = null, raf = 0;
    function draw() {
      svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.style.height = H + 'px';
      const ticksY = []; if (vis.maxY > vis.minY) { const stp = vis.maxY - vis.minY > 120 ? 40 : 20; for (let y = Math.ceil(vis.minY / stp) * stp; y <= vis.maxY; y += stp) ticksY.push(y); }
      const xOf = y => { const m = vis.map || []; if (!m.length) return W / 2; if (y <= m[0][0]) return m[0][1]; for (let i = 1; i < m.length; i++) if (y <= m[i][0]) { const a = m[i - 1], b = m[i]; return b[0] === a[0] ? b[1] : a[1] + (y - a[0]) / (b[0] - a[0]) * (b[1] - a[1]); } return m[m.length - 1][1]; };
      svg.innerHTML = `<defs><marker id="nw-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" class="nw-ah"/></marker></defs>
        <g class="nw-axis">${ticksY.map(y => `<line x1="${xOf(y)}" x2="${xOf(y)}" y1="${H - 20}" y2="${H - 15}"/><text x="${xOf(y)}" y="${H - 4}" text-anchor="middle">${y}</text>`).join('')}</g>
        <g class="nw-edges">${vis.edges.map((e, i) => `<line class="nw-edge${e[2] ? '' : ' x'}" data-i="${i}"${e[2] ? ' marker-end="url(#nw-arrow)"' : ''}/>`).join('')}</g>
        <g class="nw-nodes">${vis.nodes.map((n, i) => `<g class="nw-node${n.hop === 0 ? ' ctr' : ''}" data-i="${i}" tabindex="0" role="button" aria-label="${esc(n.name)} (${n.y || 'n.d.'}): ${esc(LAB[n.st])}"><circle r="${n.r}" fill="${COL[n.st]}"/><title>${esc(n.name)}${n.y ? ' (' + n.y + ')' : ''}</title><text class="nw-lbl" dx="${n.r + 3}" dy="3.5">${esc(short(n))}</text></g>`).join('')}</g>`;
      els.edges = [...svg.querySelectorAll('.nw-edge')]; els.nodes = [...svg.querySelectorAll('.nw-node')];
      paint();
    }
    const short = n => (n.hop === 0 || n.r >= (phone ? 12 : 10)) ? (n.name.length > 30 ? n.name.slice(0, 29) + '…' : n.name) : '';
    function paint() {
      const byId = new Map(vis.nodes.map(n => [n.id, n]));
      els.edges.forEach((el, i) => {
        const e = vis.edges[i], A = byId.get(e[0]), B = byId.get(e[1]); let dx = B.px - A.px, dy = B.py - A.py; const d = Math.sqrt(dx * dx + dy * dy) || 1; dx /= d; dy /= d;
        el.setAttribute('x1', A.px + dx * A.r); el.setAttribute('y1', A.py + dy * A.r); el.setAttribute('x2', B.px - dx * (B.r + 2)); el.setAttribute('y2', B.py - dy * (B.r + 2));
        el.classList.toggle('hl', !!st.sel && (e[0] === st.sel || e[1] === st.sel));
      });
      els.nodes.forEach((el, i) => { const n = vis.nodes[i]; el.setAttribute('transform', `translate(${n.px.toFixed(1)} ${n.py.toFixed(1)})`); el.classList.toggle('sel', n.id === st.sel); });
    }
    function kick() { cancelAnimationFrame(raf); let k = 0; const loop = () => { vis.step(Math.max(0.05, 0.5 - k / 120)); paint(); if (++k < 90 || drag) raf = requestAnimationFrame(loop); }; raf = requestAnimationFrame(loop); }

    function pt(ev) { const r = svg.getBoundingClientRect(); return [(ev.clientX - r.left) * W / r.width, (ev.clientY - r.top) * H / r.height]; }
    svg.addEventListener('pointerdown', ev => {
      const g = ev.target.closest('.nw-node'); if (!g) return;
      drag = vis.nodes[+g.dataset.i]; drag.moved = false; drag.start = [ev.clientX, ev.clientY]; svg.setPointerCapture(ev.pointerId); kick(); ev.preventDefault();
    });
    svg.addEventListener('pointermove', ev => {
      if (!drag) return;
      if (Math.hypot(ev.clientX - drag.start[0], ev.clientY - drag.start[1]) > 5) drag.moved = true;
      if (drag.moved) { const [x, y] = pt(ev); drag.px = Math.max(drag.r, Math.min(W - drag.r, x)); drag.py = Math.max(drag.r, Math.min(H - drag.r - 18, y)); }
    });
    const up = () => { if (!drag) return; const n = drag; drag = null; if (!n.moved) select(n.id); };
    svg.addEventListener('pointerup', up); svg.addEventListener('pointercancel', () => { drag = null; });
    svg.addEventListener('keydown', ev => { const g = ev.target.closest('.nw-node'); if (g && (ev.key === 'Enter' || ev.key === ' ')) { ev.preventDefault(); select(vis.nodes[+g.dataset.i].id); } });
    svg.addEventListener('dblclick', ev => { const g = ev.target.closest('.nw-node'); if (g) go(vis.nodes[+g.dataset.i].id); });

    function go(id) { if (id === st.center.id) return; if (opt.goto) opt.goto(id); else recenter(ctx.byId.get(id)); }
    function select(id) {
      st.sel = id; paint();
      const n = G.nodes.find(x => x.id === id), c = n.c, I = ctx.I && ctx.I.c[id];
      info.innerHTML = `<div class="nw-card"><div class="nw-card-h"><span class="nw-dot" style="background:${COL[n.st]}"></span><b>${esc(n.name)}</b> <span class="muted">${esc(c.cit || '')}${n.y ? ' (' + n.y + ')' : ''}</span></div>
        <div class="nw-card-m">${esc(LAB[n.st])}${n.st ? ' (computed)' : ''} · ${I ? fmt(I[2]) : fmt(n.total)} later Supreme Court citation${(I ? I[2] : n.total) === 1 ? '' : 's'}${n.hop === 0 ? ' · centre of the graph' : n.dir === 'c' ? ' · cited by the centre side' : ' · cites the centre side'}</div>
        <div class="nw-card-a"><a class="btn btn-primary" href="#/case/${esc(id)}">Open case</a>${id !== st.center.id ? `<button class="btn btn-ghost" type="button" data-center="${esc(id)}">Centre graph here</button>` : ''}</div></div>`;
      const b = info.querySelector('[data-center]'); if (b) b.addEventListener('click', () => go(id));
    }

    async function load() {
      const my = ++token;
      status.textContent = 'Loading citations…'; status.hidden = false;
      try {
        const g = await build(st.center, st.hops, phone, ctx);
        if (my !== token || !host.isConnected) return;
        G = g; refresh(true);
        q('.nw-attrib').innerHTML = `${fmt(G.nodes.length)} cases drawn${G.totalIn ? ` · ${esc(st.center.n)} is cited in ${fmt(G.totalIn)} later opinion${G.totalIn === 1 ? '' : 's'}` : ''}${G.totalOut > 1 ? ` and relies on ${fmt(G.totalOut)} Supreme Court decisions` : ''}; only the most closely related ones are shown (up to ${phone ? 9 : 16} per side, ${phone ? 36 : 60} cases in all). Sources: <a href="#/case/${esc(st.center.id)}?tab=citations">citator flags</a> read from 1893–2020 majority opinions (computed, not editorial); citation graph from the Caselaw Access Project (Harvard Law School Library) and CourtListener.`;
      } catch (e) { status.textContent = 'The network could not be loaded.'; }
    }
    function refresh(fresh) {
      vis = filtered();
      if (fresh) vis.nodes.forEach(n => { n.px = null; });
      status.hidden = true;
      if (vis.nodes.length < 2) { svg.innerHTML = ''; status.hidden = false; status.textContent = 'No connected cases match these filters.'; return; }
      layout(fresh ? 320 : 140); draw(); select(st.sel && vis.nodes.some(n => n.id === st.sel) ? st.sel : st.center.id);
    }
    function recenter(c2) { st.center = c2; st.sel = null; G = null; load(); }

    host.addEventListener('click', ev => {
      const b = ev.target.closest('.seg button'); if (!b) return;
      const k = b.parentNode.dataset.k, v = b.dataset.v; wasOn(k, v);
      if (k === 'hops') { st.hops = +v; load(); } else { st[k] = v; if (G) refresh(false); }
    });
    q('select[data-k="era"]').addEventListener('change', ev => { st.era = ev.target.value; if (G) refresh(false); });
    let rt; window.addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { if (G && host.isConnected && host.clientWidth && Math.abs(host.clientWidth - W) > 40) refresh(false); }, 250); });
    load();
  }

  // ---- entry points
  function mountCase(el, c) {
    el.innerHTML = '<p class="muted-line"><span class="spinner sm"></span> Loading the network…</p>';
    ctxP().then(ctx => mount(el, c, ctx, { goto: id => { location.hash = '#/network/' + id; } })).catch(() => { el.innerHTML = '<p class="muted-line">The network could not be loaded.</p>'; });
  }

  function view(app, id) {
    app.innerHTML = '<div class="fade-in"><div class="article article-wide"><div><p class="muted-line"><span class="spinner sm"></span> Loading…</p></div></div></div>';
    ctxP().then(ctx => {
      const c = id && ctx.byId.get(id);
      const crumbs = `<div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><span>Citation network</span></div>`;
      if (!c) {
        app.innerHTML = `<div class="fade-in"><div class="article article-wide"><div>${crumbs}<h1 class="own">Citation network</h1>
          <p class="muted-line">Pick a Supreme Court case to see the cases it cites and the later cases that cite it, coloured by treatment flag and sized by how often later opinions cite it.${id ? ' That case was not found.' : ''}</p>
          <input class="nw-search" type="search" placeholder="Search a case name…" aria-label="Search a case" autocomplete="off"><ul class="nw-results"></ul>
          <div class="nw-try"><span>Try:</span> ${['Marbury v. Madison', 'Brown v. Board of Education of Topeka', 'Miranda v. Arizona', 'Gideon v. Wainwright', 'Plessy v. Ferguson', 'Roe v. Wade'].map(n => { const k = best(ctx, n, true); return k ? `<a class="cit-chip" href="#/network/${esc(k.id)}">${esc(k.n)}</a>` : ''; }).join('')}</div></div></div></div>`;
        const inp = app.querySelector('.nw-search'), ul = app.querySelector('.nw-results');
        inp.addEventListener('input', () => { const t = inp.value.trim().toLowerCase(); ul.innerHTML = t.length < 2 ? '' : top(ctx, t).map(k => `<li><a href="#/network/${esc(k.id)}"><b>${esc(k.n)}</b> <span>${esc(k.cit || '')}${k.y ? ` (${esc(k.y)})` : ''}</span></a></li>`).join('') || '<li class="muted">No match.</li>'; });
        inp.focus();
        return;
      }
      app.innerHTML = `<div class="fade-in"><div class="article article-wide"><div>${crumbs}<h1 class="own">Citation network: ${esc(c.n)}</h1>
        <div class="publine">${c.cit ? esc(c.cit) + ' · ' : ''}${c.y ? esc(c.y) : ''} · <a href="#/case/${esc(c.id)}">Open the case page</a> · <a href="#/network">Pick another case</a></div><div id="nw-host"></div></div></div></div>`;
      document.title = 'Citation network: ' + c.n;
      mount(app.querySelector('#nw-host'), c, ctx, {});
    }).catch(() => { app.innerHTML = '<div class="prose"><h1>Couldn’t load the network</h1><p>The data did not load. Check your connection and try again.</p></div>'; });
  }
  const imp = (ctx, k) => { const m = ctx.I && ctx.I.c[k.id]; return m ? m[2] : 0; };
  const top = (ctx, t) => [...ctx.byId.values()].filter(k => /\sv\.\s/.test(k.n) && k.n.toLowerCase().includes(t)).sort((a, b) => imp(ctx, b) - imp(ctx, a)).slice(0, 12);
  const best = (ctx, name) => { const l = name.toLowerCase(); return [...ctx.byId.values()].filter(k => k.n.toLowerCase().startsWith(l)).sort((a, b) => imp(ctx, b) - imp(ctx, a))[0]; };

  window.LexNetwork = { mountCase, view };
})();
