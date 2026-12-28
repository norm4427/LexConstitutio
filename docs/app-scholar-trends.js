/* Full-text citation analytics. Loaded only from the citation trends tab. */
(() => {
  'use strict';

  // Each ordered pair of OpenAlex identities receives at most one credit per article pair.
  function network(data, articles, normName) {
    const names = new Map(), incoming = new Map(), outgoing = new Map();
    const authors = articles.map(a => {
      const ids = new Set();
      for (const name of a.a || []) {
        const id = data.people[normName(name)];
        if (!id) continue;
        if (!names.has(id)) names.set(id, name);
        ids.add(id);
      }
      return ids;
    });
    function add(index, id, other, s, t) {
      if (!index.has(id)) index.set(id, new Map());
      const m = index.get(id);
      if (!m.has(other)) m.set(other, []);
      m.get(other).push([s, t]);
    }
    for (const [t, sources] of Object.entries(data.links)) {
      for (const s of sources) for (const from of authors[s]) for (const to of authors[t]) {
        if (from === to) continue;
        add(outgoing, from, to, s, +t);
        add(incoming, to, from, s, +t);
      }
    }
    return { names, incoming, outgoing };
  }

  let graph;
  window.LexScholarTrends = function (el, d, params, ctx) {
    const { esc, fmt, hashFor, articleHref, authorHref, byId, normName, pager, bindPager } = ctx;
    const articles = d.ids.map(id => byId.get(id));
    if (articles.some(a => !a)) throw new Error('Stale article index');
    const href = p => hashFor('impact', { view: 'trends', ...p });
    const paper = id => href({ paper: id });
    const author = id => href({ scholar: id });
    const selected = byId.get(params.get('paper'));
    const who = params.get('scholar'), tab = who ? 'scholars' : selected ? 'years' : params.get('tab');
    const tabs = [['rising', 'Rising articles'], ['years', 'By year'], ['scholars', 'Scholar links']];
    const active = tabs.some(([k]) => k === tab) ? tab : 'rising';
    const link = a => `<a class="t" href="${articleHref(a)}">${esc(a.t)}</a>`;
    const names = a => (a.a || []).map(n => `<a href="${authorHref(n)}">${esc(n)}</a>`).join(', ');
    const rate = (n, base) => 1000 * n / base;
    const nav = `<nav class="seg" style="margin:16px 0" aria-label="Citation trends">${tabs.map(([k, label]) =>
      `<a class="${k === active ? 'on' : ''}" href="${href({tab:k})}">${label}</a>`).join('')}</nav>`;
    let content, navigate;
    const pageOf = n => Math.max(1, Math.min(Math.ceil(n / 20), parseInt(params.get('page'), 10) || 1));
    if (active === 'rising') {
      const page = pageOf(d.rising.length), offset = (page - 1) * 20;
      const [base, recent] = d.periods;
      content = `<h2>Rising articles</h2>
        <p>${fmt(d.rising.length)} articles published before ${d.end-5} gained citations per 1,000 analyzed texts, with at least five recent citing articles. The comparison covers ${fmt(base)} texts in ${d.end-5}–${d.end-3} and ${fmt(recent)} in ${d.end-2}–${d.end}.</p>
        <ol class="rank">${d.rising.slice(offset, offset+20).map(([index, old, now], i) => {
          const a = articles[index], gain = rate(now, recent) - rate(old, base);
          return `<li><span class="rank-n">${offset+i+1}</span><div>
            <a class="rank-t" data-scroll-top href="${paper(a.id)}">${esc(a.t)}</a>
            <div class="rank-m">${names(a)} · ${a.y}</div>
            <a class="link-arrow" data-scroll-top href="${paper(a.id)}">${old} → ${now} citing articles</a></div>
            <div class="rank-c"><b>+${gain < .05 ? gain.toPrecision(2) : gain.toFixed(1)}</b><span>per 1,000</span></div></li>`;
        }).join('')}</ol>${pager(d.rising.length, page, 'trends', 20)}`;
      navigate = n => href({page:n});
    } else if (active === 'years') {
      const grouped = new Map();
      if (selected) for (const i of d.links[d.ids.indexOf(selected.id)] || []) {
        const a = articles[i];
        if (!grouped.has(a.y)) grouped.set(a.y, []);
        grouped.get(a.y).push(a);
      }
      const rows = d.annual.filter(([y]) => !selected || grouped.has(y)).slice().reverse();
      const count = ([y, , n]) => selected ? grouped.get(y).length : n;
      const max = Math.max(1, ...rows.map(count));
      content = (selected ? `<h2>${link(selected)}</h2><p>${names(selected)} · ${selected.y}</p>
        <p>Open a year to see the citing articles. Only years with matching citations appear.</p>`
        : '<h2>Citations by publication year</h2><p>Each bar counts links from articles published that year to other indexed articles. Coverage varies by year.</p>') +
        (rows.length ? `<ul class="mini-list">${rows.map(row => {
          const [year, texts] = row, n = count(row);
          const label = `<b>${year}${year > d.end ? ' (partial)' : ''}</b> · ${fmt(n)} ${selected ? n === 1 ? 'citing article' : 'citing articles' : 'links'} · ${fmt(texts)} texts analyzed`;
          return `<li>${selected ? `<details><summary style="cursor:pointer">${label}</summary>${grouped.get(year).map(a => `<p>${link(a)}</p>`).join('')}</details>` : label}
            <div class="rank-bar" style="margin-top:6px"><i style="width:${100*n/max}%"></i></div></li>`;
        }).join('')}</ul>` : '<p>No eligible citing articles found.</p>');
    } else {
      graph ||= network(d, articles, normName);
      const { names: labels, incoming, outgoing } = graph;
      const entries = m => [...(m || [])].sort((a,b) => b[1].length - a[1].length);
      const person = id => `<a class="t" data-scroll-top href="${author(id)}">${esc(labels.get(id))}</a>`;
      const detail = (from, to, pairs) => `<li>${person(from)} → ${person(to)}
        <details><summary style="cursor:pointer">${fmt(pairs.length)} article ${pairs.length === 1 ? 'pair' : 'pairs'}</summary>
        ${pairs.map(([s,t]) => `<p>${link(articles[s])} (${articles[s].y}) cites ${link(articles[t])} (${articles[t].y})</p>`).join('')}</details></li>`;
      const choices = [...labels].filter(([id]) => incoming.has(id) || outgoing.has(id)).sort((a,b) => a[1].localeCompare(b[1]));
      content = `<h2>Who cites whom?</h2><p>Each arrow points from a citing author to a cited author. Each distinct article pair counts once for each author combination. Only authors matched to <a href="https://openalex.org" target="_blank" rel="noopener">OpenAlex</a> are included. Links to the same author ID are excluded. Citations between papers with shared authors count toward links between different coauthors. Identity matches may be incomplete.</p>
        <label>Explore a scholar<select class="select" id="scholar-select" style="width:100%;max-width:100%"><option value="">Most frequent links</option>
        ${choices.map(([id,name]) => `<option value="${id}" ${id === who ? 'selected' : ''}>${esc(name)}</option>`).join('')}</select></label>`;
      if (who && labels.has(who)) {
        const name = labels.get(who);
        content += `<h2><a href="${authorHref(name)}">${esc(name)} ↗</a></h2>`;
        for (const [index, title] of [[outgoing, 'Cites'], [incoming, 'Cited by']]) {
          const list = entries(index.get(who));
          content += `<h3>${title} · ${fmt(list.length)}</h3><ul class="mini-list">${list.map(([other, pairs]) =>
            index === outgoing ? detail(who, other, pairs) : detail(other, who, pairs)).join('')}</ul>`;
        }
      } else if (who) content += '<p>No cross-author links found for this scholar.</p>';
      else {
        const top = [...outgoing].flatMap(([from,m]) => [...m].map(([to,pairs]) => [from,to,pairs]))
          .sort((a,b) => b[2].length - a[2].length).slice(0,25);
        content += `<h3>25 most frequent links</h3><ul class="mini-list">${top.map(row => detail(...row)).join('')}</ul>`;
      }
    }
    el.innerHTML = nav + `<div class="panel" style="overflow-wrap:anywhere">${content}</div>`;
    if (navigate) bindPager(n => { location.hash = navigate(n); });
    const input = el.querySelector('#scholar-select');
    if (input) input.onchange = () => { location.hash = input.value ? author(input.value) : href({tab:'scholars'}); };
  };
})();
