/* Appeals decisions the site has no opinion for, nearly all from before 2010: found by name or cite in search, and a page for each
   (#/appeals/270-F.3d-203) with how later courts describe it. Data: site-data/older/ (scripts/build_older_appeals.py).
   Test: tests/older-appeals.cjs */
(function () {
  'use strict';
  const C = window.LexCore, esc = C.esc;
  const shard = s => { let h = 0; for (const ch of s) h = (h * 31 + ch.charCodeAt(0)) % 65521; return h % 512; };   // shard() there
  const words = s => [...new Set(s.toLowerCase().replace(/’/g, "'").replace(/'s /g, ' ').replace(/['.]/g, '').replace(/[^a-z0-9]+/g, ' ').split(' ').filter(w => w.length > 1))];
  const read = (sub, V, n) => C.loadScriptOnce(C.bulkUrl(`older/${sub}/${n}.js`)).then(() => (window[V] || {})[n]);
  const citeOf = k => k.replace(/-/g, ' ');
  const href = (k, at) => `#/appeals/${k}${at ? '/' + (at + 1) : ''}`;
  const CITE = /\b(\d{1,4}) ?(F\. ?(?:2d|3d|4th)|F(?:2d|3d|4th)|F\. ?App['’]?x) ?(\d{1,5})\b/i;
  function key(q) {
    const m = CITE.exec(q.replace(/\bF ?\.? ?([234])(d|th)\b/i, 'F.$1$2'));
    return m && !/app/i.test(m[2]) ? `${+m[1]}-F.${/[234](?:d|th)/i.exec(m[2])[0].toLowerCase()}-${+m[3]}` : '';
  }
  const at = k => read('r', 'OLDER_R', shard(k)).then(R => (R && R[k]) || []);

  // words of a search that are not part of a case's name
  const FILLER = new Set(['v', 'vs', 'the', 'of', 'and', 'in', 're', 'case', 'decision', 'opinion', 'cir', 'circuit', 'court', 'appeals', 'what', 'did', 'hold', 'does', 'say', 'is', 'was', 'about', 'for', 'no', 'et', 'al', 'ex', 'parte', 'rel']);
  /* find(q) -> [{key, at, name, court, year, n, cite, href}], best first: the decision at a cite, or those whose names have the search's
     words. `v.` in the search asks for both sides; without one, only a rare name counts. */
  async function find(q, limit = 5) {
    const k = key(q);
    if (k) return (await at(k)).map((r, i) => ({ key: k, at: i, name: r[0], court: r[1], year: +r[2].slice(0, 4), n: r[4], cite: citeOf(k), href: href(k, i), score: 1 }));
    const M = await C.loadData('older-meta', 'OLDER_META'), common = new Set(M.words);
    const vs = /\sv(?:s?\.|s)?\s/i.test(q), W = words(q).filter(w => !FILLER.has(w) && !/^(1[89]|20)\d\d$/.test(w)), year = (/\b(1[89]\d\d|20\d\d)\b/.exec(q) || [])[1];
    const rare = W.filter(w => !common.has(w));
    if (!rare.length || W.length > 9) return [];
    const lists = await Promise.all(rare.slice(0, 5).map(w => read('n', 'OLDER_N', shard(w)).then(L => (L || []).filter(r => words(r[1]).includes(w)), () => [])));
    const got = new Map();
    for (const L of lists) for (const r of L) got.set(r[0] + '/' + r[5], r);
    const df = w => { const i = rare.indexOf(w); return i < 0 || i > 4 ? 1500 : Math.max(1, lists[i].length); }, idf = w => Math.log(100000 / df(w));
    const all = W.reduce((s, w) => s + idf(w), 0), [left, right] = vs ? q.split(/\sv(?:s?\.|s)?\s/i).map(s => words(s).filter(w => W.includes(w))) : [[], []];
    return [...got.values()].map(r => {
      const N = new Set(words(r[1])), sides = r[1].split(' v. ').map(s => new Set(words(s))), hit = W.filter(w => N.has(w)).reduce((s, w) => s + idf(w), 0) / all;
      // both parties as typed, on either side
      const both = !vs || sides.length === 2 && [[0, 1], [1, 0]].some(([a, b]) => left.some(w => sides[a].has(w)) && (right.some(w => sides[b].has(w)) || !right.length));
      const extra = [...N].filter(w => !W.includes(w) && !FILLER.has(w)).length;
      return { key: r[0], at: r[5], name: r[1], court: r[2], year: r[3], n: r[4], cite: citeOf(r[0]), href: href(r[0], r[5]), both,
        score: hit - .015 * Math.min(extra, 8) + .02 * Math.log10(r[4]) + (year && +year === r[3] ? .3 : 0) };
    }).filter(r => r.both && r.score >= (vs ? .6 : .72)).sort((a, b) => b.score - a.score).slice(0, limit);
  }

  function group(L) {
    return `<section class="sx-group sx-older" aria-label="Older appeals decisions"><div class="sx-gh"><h3>Not on this site, but described by later courts</h3></div>
      <ul class="sx-list">${L.map(r => `<li><a href="${esc(r.href)}"><b>${esc(r.name)}</b></a><div class="m">${esc(r.court)} · ${esc(r.cite)} · ${r.year} · described in ${C.fmt(r.n)} later decisions</div></li>`).join('')}</ul></section>`;
  }

  /* the card on a citation inside an opinion (app-opinion.js): what the cited decision is, and what later courts say it held */
  async function card(k, out) {
    const L = await at(k).catch(() => []), short = t => t.length > 230 ? t.slice(0, 229).replace(/\s+\S*$/, '') + '…' : t;
    const read = `<a href="${esc(out)}" target="_blank" rel="noopener">Read it on CourtListener ↗</a>`;
    if (!L.length) return { found: false, html: `<b>${esc(citeOf(k))}</b><div class="m">This decision isn’t on the site.</div>${read}` };
    return { found: true, html: L.slice(0, 2).map((r, i) => `<b>${esc(r[0])}</b><div class="m">${esc(r[1])} · ${esc(citeOf(k))} · ${r[2].slice(0, 4)}</div>
      ${r[5][0] ? `<p>${esc(short(r[5][0][0]))} <span class="m">(${esc([r[5][0][2][0][0], r[5][0][2][0][1]].filter(Boolean).join(' '))})</span></p>` : ''}<a href="${esc(href(k, i))}">${r[5][0] ? 'How later courts describe it' : 'About this decision'} →</a>`).join('<hr>') + `<br>${read}` };
  }

  const day = d => C.fmtDate ? C.fmtDate(d) : d;
  async function view(seg) {
    const app = document.getElementById('app'), k = decodeURIComponent(seg[1] || '').replace(/^(\d+)-F(\d)/, '$1-F.$2'), i = Math.max(0, (+seg[2] || 1) - 1);
    const cite = citeOf(k), L = /^\d+-F\.(2d|3d|4th)?-\d+$/.test(k) ? await at(k) : [], r = L[i];
    const head = h => `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/circuits">Courts of appeals</a><span>/</span><span>${esc(cite)}</span></div>${h}</div>`;
    const cl = k && `https://www.courtlistener.com/c/${encodeURIComponent(k.split('-')[1] || '')}/${k.split('-')[0]}/${k.split('-')[2] || ''}/`;
    if (!r) {
      document.title = `${cite} | Lex Constitutio`;
      app.innerHTML = head(`<h1>${esc(cite || 'Appeals decision')}</h1><p>This decision isn’t on the site.${/^\d+-F/.test(k) ? ` <a href="${esc(cl)}" target="_blank" rel="noopener">Look for it on CourtListener ↗</a>` : ''}</p>`);
      return;
    }
    const [name, court, date, id, n, D] = r, year = date.slice(0, 4);
    document.title = `${name} | Lex Constitutio`;
    app.innerHTML = `${head(`<h1>${esc(name)}</h1><p class="muted-line">${esc(court)} · ${esc(cite)} · ${esc(day(date))}</p>
      <p style="margin:12px 0">The opinion itself isn’t on this site. Below is what later courts say about it.</p>
      <p><a class="btn btn-primary btn-sm" href="https://www.courtlistener.com/opinion/${encodeURIComponent(id)}/x/" target="_blank" rel="noopener">Read the opinion on CourtListener ↗</a>
        <button type="button" class="btn btn-ghost btn-sm" data-cc>Copy citation</button></p>`)}
      <div class="sx-wrap older"><div class="described" data-od></div><div data-cs style="margin-top:20px"></div>
      ${L.length > 1 ? `<p class="muted-line">Also at ${esc(cite)}: ${L.map((o, j) => j === i ? '' : `<a href="${href(k, j)}">${esc(o[0])}</a>`).filter(Boolean).join('; ')}</p>` : ''}</div>`;
    const full = `${name}, ${cite} (${court} ${year})`, b = app.querySelector('[data-cc]');
    b.onclick = () => navigator.clipboard.writeText(full).then(() => { b.textContent = 'Copied'; setTimeout(() => { b.textContent = 'Copy citation'; }, 1600); }, () => { b.textContent = full; });
    const box = app.querySelector('[data-od]'), cs = app.querySelector('[data-cs]');
    C.loadScriptOnce('app-described.js').then(() => {
      if (box.isConnected) box.innerHTML = `<h2>How later courts describe it</h2>${D.length ? `<ul>${D.map(x => window.LexDescribed.item(x, 0)).join('')}</ul>` : ''}
        <p class="muted-line">${D.length ? 'What later opinions say in parentheses when they cite this decision, the most repeated first. ' : ''}${C.fmt(n)} later decisions describe it. These are the later courts’ words, not a statement of current law; check that the decision is still good law. Opinions collected by <a href="https://www.courtlistener.com/" target="_blank" rel="noopener">CourtListener</a> (Free Law Project).</p>`;
    });
    C.loadScriptOnce('app-citing-search.js').then(() => { if (cs.isConnected) window.LexCitingSearch.mount(cs, { name, cites: [cite] }); });
  }
  window.LexOlder = { find, group, view, key, words, at, href, card };
})();
