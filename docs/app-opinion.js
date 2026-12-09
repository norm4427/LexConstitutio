/* The Opinion tab on case pages: the Court's opinions as integrated text (data/op/<id>.js, built by scripts/build_opinions.py;
   format in PLANS/opinion-reader.md). Opinion of the Court, concurrences and dissents with their authors; *page markers (tap
   one to copy a pin cite); footnotes in a popover on tap; cited cases, statutes, Constitution clauses and law review
   articles as links with a hover/tap card; a table of authorities. Text size is remembered in localStorage (cl-op-size).
   app.js calls LC_OPINION.show(panel, case, ctx) when the tab opens. */
(function () {
  const KIND = { majority: 'Opinion of the Court', plurality: 'Plurality opinion', concurrence: 'Concurring opinion', dissent: 'Dissenting opinion',
    part: 'Concurring in part, dissenting in part', percuriam: 'Per curiam', other: 'Opinion' };
  const ORD = ['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth', 'Ninth', 'Tenth', 'Eleventh', 'Twelfth', 'Thirteenth',
    'Fourteenth', 'Fifteenth', 'Sixteenth', 'Seventeenth', 'Eighteenth', 'Nineteenth', 'Twentieth', 'Twenty-first', 'Twenty-second', 'Twenty-third',
    'Twenty-fourth', 'Twenty-fifth', 'Twenty-sixth', 'Twenty-seventh'];
  const ROM = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII'];
  const SIZES = [16, 18, 20, 22];
  let pop = null, popTimer = 0, popFor = null;

  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  function unitLabel(id) {
    let m = /^am(\d+)(?:s(\d+))?$/.exec(id);
    if (m) return `${ORD[m[1] - 1] || 'Amendment ' + m[1]} Amendment${m[2] ? ', § ' + m[2] : ''}`;
    m = /^a(\d)s(\d+)c(\d+)$/.exec(id);
    if (m) return `Article ${ROM[m[1]]}, § ${m[2]}, cl. ${m[3]}`;
    return id === 'pre' ? 'Preamble' : id;
  }

  function shortAuthor(a) {
    a = (a || '').replace(/\s+/g, ' ').trim();
    a = a.split(/,? with whom|,? joined by| delivered |, dissenting|, concurring/i)[0].replace(/[,.:;\s]+$/, '');
    return a.length > 70 ? a.slice(0, 67) + '…' : a;
  }

  function Reader(panel, c, d, ctx) {
    const caseOf = id => ctx.caseById(id);
    const artById = (() => { let m = null; return id => { if (!m) m = new Map((ctx.articles || []).map(a => [a.id, a])); return m.get(id); }; })();
    const hashFor = ctx.hashFor;
    const year = x => (x && ((x.dec || '').slice(0, 4) || x.y || x.t)) || '';
    const statutes = () => (window.STATUTES && window.STATUTES.statutes) || [];
    const statName = id => { const s = statutes().find(x => x.id === id); return s ? s.n : 'Statute'; };

    function href(t, g) {
      if (t === 'c') return `#/case/${g}`;
      if (t === 'a') return '#/article/' + encodeURIComponent(g);
      if (t === 's') return `#/statutes/${g}`;
      if (t === 'k') return hashFor('corner/constitution', { c: g });
      return '';
    }

    // Constitution and statute mentions repeat a lot ("Second Amendment" 137 times in Heller): link one again only after 10 paragraphs
    const thinned = new Map();
    d.ops.forEach(o => { const last = {}; o.p.forEach((p, pi) => { const set = new Set(); p[4].forEach((x, xi) => {
      if (x[2] !== 'k' && x[2] !== 's') { set.add(xi); return; }
      const key = x[2] + x[3];
      if (last[key] === undefined || pi - last[key] >= 10) { set.add(xi); last[key] = pi; }
    }); thinned.set(p, set); }); });

    // one paragraph to HTML: stand-off annotations (stars, notes, italics, cites) are merged by offset
    function paraHtml(p, oi, withNotes) {
      const [t, stars, notes, ital, cites] = p;
      const shown = thinned.get(p);
      const cs = cites.filter((x, xi) => x[2] !== 'x' && (!shown || shown.has(xi))).map(x => {
        let s = x[0];
        if (x[2] === 'c') for (const [a, b] of ital) if (b <= s && s - b <= 3 && /^[,\s]*$/.test(t.slice(b, s)) && (/ v\. /.test(t.slice(a, b)) || /^(In re|Ex parte)/.test(t.slice(a, b)))) s = Math.min(s, a);
        return { s, e: x[1], t: x[2], g: x[3], pin: x[4] };
      });
      const pts = new Set([0, t.length]);
      ital.forEach(([a, b]) => { pts.add(a); pts.add(b); });
      cs.forEach(x => { pts.add(x.s); pts.add(x.e); });
      stars.forEach(x => pts.add(x[0]));
      (withNotes ? notes : []).forEach(x => pts.add(x[0]));
      const xs = [...pts].filter(v => v >= 0 && v <= t.length).sort((a, b) => a - b);
      let out = '';
      for (let i = 0; i < xs.length; i++) {
        const x = xs[i], y = xs[i + 1];
        stars.forEach(m => { if (m[0] === x) out += `<span class="op-pg" data-pg="${esc(m[1])}" role="button" tabindex="0" title="Page ${esc(m[1])}. Tap to copy a pin cite">[*${esc(m[1])}]</span>`; });
        if (withNotes) notes.forEach(m => { if (m[0] === x) out += `<sup class="op-fn" data-o="${oi}" data-f="${m[1]}" role="button" tabindex="0">${esc(d.ops[oi].fn[m[1]][0])}</sup>`; });
        if (y === undefined) break;
        let seg = esc(t.slice(x, y));
        if (ital.some(([a, b]) => a <= x && y <= b)) seg = `<i>${seg}</i>`;
        const ct = cs.find(q => q.s <= x && y <= q.e);
        if (ct && ct.s === x) out += `<a class="op-cite op-${ct.t}" href="${esc(href(ct.t, ct.g))}" data-t="${ct.t}" data-g="${esc(ct.g)}">`;
        out += seg;
        if (ct && ct.e === y) out += '</a>';
      }
      return out;
    }

    // the author line and "delivered the opinion of the Court." repeat the heading
    const trim = x => (x || '').replace(/[,.:;\s]+$/, '');
    const lead = (o, pi) => o.a && ((pi === 0 && trim(o.p[0][0]) === trim(o.a)) || (pi === 1 && trim(o.p[0][0]) === trim(o.a) && o.p[1][0].length < 140 && /^(delivered|announced|dissenting|concurring|filed|in which|with whom|per curiam)/i.test(o.p[1][0])));

    // the table of authorities: every linked authority, how many times it is cited
    function authorities() {
      const m = new Map();
      d.ops.forEach((o, oi) => o.p.forEach((p, pi) => p[4].forEach(x => {
        if (x[2] === 'x') return;
        const k = x[2] + '|' + x[3];
        const e = m.get(k) || { t: x[2], g: x[3], n: 0, at: `op${oi}-p${pi}` };
        e.n++; m.set(k, e);
      })));
      return [...m.values()];
    }
    function toaHtml() {
      const A = authorities();
      const sec = (t, title, name, sub) => {
        const L = A.filter(x => x.t === t).map(x => ({ x, name: name(x.g) })).sort((a, b) => b.x.n - a.x.n || String(a.name.n).localeCompare(String(b.name.n)));
        return L.length ? `<div class="op-toa-sec"><h4>${title} <span>${L.length}</span></h4><ul>${L.map(({ x, name }) =>
          `<li><a class="op-cite" href="${esc(href(x.t, x.g))}" data-t="${x.t}" data-g="${esc(x.g)}">${esc(name.n)}</a>${name.m ? ` <span class="m">${esc(name.m)}</span>` : ''}` +
          ` <a class="op-toa-at" href="#" data-at="${x.at}" title="Go to the first citation">${x.n}×</a></li>`).join('')}</ul></div>` : '';
      };
      return sec('c', 'Cases', g => { const k = caseOf(g); return k ? { n: k.n, m: [k.cit, year(k)].filter(Boolean).join(' · ') } : { n: g }; }) +
        sec('k', 'Constitution', g => ({ n: unitLabel(g) })) +
        sec('s', 'Statutes', g => ({ n: statName(g) })) +
        sec('a', 'Law review articles', g => { const a = artById(g); return a ? { n: a.t, m: [(a.a || [])[0], a.y].filter(Boolean).join(', ') } : { n: g }; });
    }

    // ------------- page
    const size = Math.min(SIZES.length - 1, Math.max(0, +(localStorage.getItem('cl-op-size') || 1)));
    let sz = size;
    const count = authorities().length;
    // each opinion (majority, concurrences, dissents) is its own view, chosen by ?op=N in the hash so Back works
    const opHref = i => `#/case/${c.id}?tab=opinion${i ? '&op=' + i : ''}`;
    let cur = +(new URLSearchParams((location.hash.split('?')[1]) || '').get('op') || 0); if (!(cur >= 0 && cur < d.ops.length)) cur = 0;
    panel.innerHTML = `<div class="op-reader" style="--op-size:${SIZES[sz]}px">
      <div class="op-bar">
        <div class="op-toc" role="navigation" aria-label="Opinions">${d.ops.map((o, i) => `<a href="${opHref(i)}" data-scroll-top class="${i === cur ? 'on' : ''}"${i === cur ? ' aria-current="page"' : ''}>${esc(KIND[o.k] || 'Opinion')}${i || o.k !== 'majority' ? ` <span>${esc(shortAuthor(o.a))}</span>` : ''}</a>`).join('')}</div>
        <div class="op-tools"><button type="button" data-act="toa" aria-expanded="false">Table of authorities (${count})</button>
          <span class="op-size"><button type="button" data-act="dn" aria-label="Smaller text">A−</button><button type="button" data-act="up" aria-label="Larger text">A+</button></span>${window.LexFocus ? LexFocus.button() : ''}</div>
      </div>
      <div class="op-toa" hidden>${toaHtml() || '<p class="muted-line">No linked authorities.</p>'}</div>
      <div class="op-text">${d.ops.map((o, oi) => `<section class="op-sec" id="op${oi}"${oi === cur ? '' : ' hidden'}>
        <h3>${esc(KIND[o.k] || 'Opinion')}${o.a ? `<span>${esc(shortAuthor(o.a))}</span>` : ''}</h3>
        ${o.p.map((p, pi) => lead(o, pi) ? '' : `<p id="op${oi}-p${pi}"${p[5] ? ' class="op-bq"' : ''}>${paraHtml(p, oi, true)}</p>`).join('')}
        ${o.fn.length ? `<details class="op-notes"><summary>Footnotes (${o.fn.length})</summary>${o.fn.map((f, fi) => `<div class="op-note" id="op${oi}-n${fi}"><b>${esc(f[0])}</b> ${f[1].map(q => `<span>${paraHtml(q, oi, false)}</span>`).join(' ')}</div>`).join('')}</details>` : ''}
      </section>`).join('')}</div>
      <p class="op-src">Text: ${esc(d.src)}. [*N] marks the start of page N of ${esc(d.cite.replace(/ \d+$/, ''))}; tap it to copy a pin cite. Links to cases, statutes, constitutional clauses and law review articles are matched automatically by citation. Check quotations against the official report.</p>
    </div>`;
    const root = panel.querySelector('.op-reader');
    if (window.LexFocus) {
      const op = d.ops[cur] || {}, back = location.hash;
      LexFocus.attach(root.querySelector('.lf-btn'), { target: root, doc: 'case:' + c.id, chLabel: c.n || d.cite, title: c.n || d.cite,
        cite: [c.n, d.cite].filter(Boolean).join(', ') + (op.a ? ` (${shortAuthor(op.a)})` : ''), href: () => back });
    }

    // ------------- popover cards
    function ensurePop() {
      if (!pop) { pop = document.createElement('div'); pop.className = 'op-pop'; pop.hidden = true; document.body.appendChild(pop);
        pop.addEventListener('mouseenter', () => clearTimeout(popTimer)); pop.addEventListener('mouseleave', () => hidePop(250)); }
      return pop;
    }
    function hidePop(delay) { clearTimeout(popTimer); popTimer = setTimeout(() => { if (pop) pop.hidden = true; popFor = null; }, delay || 0); }
    function showPop(anchor, html) {
      ensurePop(); clearTimeout(popTimer); popFor = anchor;
      pop.innerHTML = html; pop.hidden = false;
      const r = anchor.getBoundingClientRect(), w = Math.min(340, innerWidth - 16);
      pop.style.width = w + 'px';
      const h = pop.offsetHeight;
      let left = Math.max(8, Math.min(r.left, innerWidth - w - 8));
      let top = r.bottom + 6 < innerHeight - h ? r.bottom + 6 : Math.max(8, r.top - h - 6);
      pop.style.left = left + scrollX + 'px'; pop.style.top = top + scrollY + 'px';
    }
    function cardFor(a) {
      const t = a.dataset.t, g = a.dataset.g;
      if (t === 'c') {
        const k = caseOf(g); if (!k) return '';
        return `<b>${esc(k.n)}</b><div class="m">${esc([k.cit, year(k)].filter(Boolean).join(' · '))}</div>${k.ds ? `<p>${esc(k.ds.length > 220 ? k.ds.slice(0, 217).replace(/\s\S*$/, '') + '…' : k.ds)}</p>` : ''}<a href="#/case/${esc(g)}">Open the case →</a>`;
      }
      if (t === 'a') {
        const x = artById(g); if (!x) return '';
        return `<b>${esc(x.t)}</b><div class="m">${esc([(x.a || []).slice(0, 2).join(', '), x.y].filter(Boolean).join(' · '))}</div><a href="#/article/${encodeURIComponent(g)}">Open the article →</a>`;
      }
      if (t === 's') return `<b>${esc(statName(g))}</b><div class="m">Statute page</div><a href="#/statutes/${esc(g)}">Open the statute →</a>`;
      if (t === 'k') return `<b>${esc(unitLabel(g))}</b><div class="m">The Annotated Constitution</div><a href="${esc(hashFor('corner/constitution', { c: g }))}">Open the clause →</a>`;
      return '';
    }
    const canHover = matchMedia('(hover: hover)').matches;
    root.addEventListener('mouseover', e => {
      const a = e.target.closest && e.target.closest('a.op-cite');
      if (a && canHover && !a.closest('.op-toa')) { const h = cardFor(a); if (h) showPop(a, h); }
    });
    root.addEventListener('mouseout', e => { if (e.target.closest && e.target.closest('a.op-cite') && canHover) hidePop(250); });
    root.addEventListener('click', e => {
      const t = e.target;
      const cite = t.closest('a.op-cite');
      if (cite && !canHover && !cite.closest('.op-toa')) {
        const h = cardFor(cite);
        if (h && popFor !== cite) { e.preventDefault(); showPop(cite, h); return; }
      }
      const fn = t.closest('.op-fn');
      if (fn) {
        const f = d.ops[+fn.dataset.o].fn[+fn.dataset.f];
        if (popFor === fn) { hidePop(); return; }
        showPop(fn, `<div class="op-fnpop"><b>${esc(f[0])}</b> ${f[1].map(q => `<span>${paraHtml(q, +fn.dataset.o, false)}</span>`).join('<br>')}</div>`);
        return;
      }
      const pg = t.closest('.op-pg');
      if (pg) {
        const pin = `${d.cite}, ${pg.dataset.pg}`;
        (navigator.clipboard ? navigator.clipboard.writeText(pin) : Promise.reject()).then(() => showPop(pg, `Copied pin cite: <b>${esc(pin)}</b>`), () => showPop(pg, `Pin cite: <b>${esc(pin)}</b>`));
        setTimeout(() => { if (popFor === pg) hidePop(); }, 2200);
        return;
      }
      const go = t.closest('[data-go]');
      if (go) { e.preventDefault(); document.getElementById(go.dataset.go).scrollIntoView({ behavior: 'smooth', block: 'start' }); return; }
      const at = t.closest('[data-at]');
      if (at) {
        e.preventDefault();
        const el = document.getElementById(at.dataset.at);
        if (el && el.closest('.op-sec').hidden) { location.hash = opHref(+at.dataset.at.match(/^op(\d+)/)[1]); return; }
        if (el) { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); el.classList.add('op-flash'); setTimeout(() => el.classList.remove('op-flash'), 1800); }
        return;
      }
      const act = t.closest('[data-act]');
      if (act) {
        const a = act.dataset.act;
        if (a === 'toa') { const box = root.querySelector('.op-toa'); box.hidden = !box.hidden; act.setAttribute('aria-expanded', String(!box.hidden)); }
        else { sz = Math.min(SIZES.length - 1, Math.max(0, sz + (a === 'up' ? 1 : -1))); localStorage.setItem('cl-op-size', sz); root.style.setProperty('--op-size', SIZES[sz] + 'px'); }
        return;
      }
      if (!t.closest('.op-pop')) hidePop();
    });
    root.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('.op-fn, .op-pg')) { e.preventDefault(); e.target.click(); } });
    document.addEventListener('click', e => { if (pop && !pop.hidden && !e.target.closest('.op-reader') && !e.target.closest('.op-pop')) hidePop(); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape') hidePop(); });
    window.addEventListener('hashchange', () => { if (pop) pop.hidden = true; });
  }

  window.LC_OPINION = {
    has(id) { const ix = window.OPINION_INDEX || {}; return (ix.ids || []).includes(id) || (ix.r2 || []).includes(id); },
    show(panel, c, ctx) {
      const ix = window.OPINION_INDEX || {};
      // opinions in the repo load from data/op/; the rest from the R2 mirror (a <script> tag, so no CORS involved)
      // circuit opinions (app-circuits.js) pass their own R2 path in ctx.file
      const file = ctx.file || ((ix.ids || []).includes(c.id) || !ix.base ? 'data/op/' : ix.base) + c.id.replace('/', '_');
      panel.innerHTML = '<p class="muted-line"><span class="spinner sm"></span> Loading the opinion…</p>';
      const need = [ctx.loadScriptOnce(file + '.js')];
      need.push(ctx.loadData('statutes', 'STATUTES').catch(() => null));
      return Promise.all(need).then(() => {
        const d = (window.OPINIONS || {})[c.id];
        if (!d) throw new Error('The opinion text is not available');
        Reader(panel, c, d, ctx);
      }).catch(e => { panel.innerHTML = `<p class="muted-line">${esc(e.message)}. ${esc(ctx.fallback || 'The opinion is on the Overview tab as a PDF.')}</p>`; });
    }
  };
})();
