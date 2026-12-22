/* Two Supreme Court decisions side by side (#/compare?a=<case id>&b=<case id>), and "Often cited together" on a case page's
   Citations tab. Loaded by app.js. Data: data/cited/<xx>.js (scripts/build_cited_together.py: what each opinion cites, who cites
   it, and what it is cited with), the case's small files (case/, casex/, case-doctrines/), data/passages (the question and
   holding in the Court's words) and data/citator (how the later of the two treated the earlier). */
(function () {
  'use strict';
  const C = window.LexCore, { app, esc, fmt, fmtDate, hashFor, loadData, loadScriptOnce } = C;
  const EX = [['1965/759', '1999/99-5525', 'Miranda and Dickerson'], ['1970/1873', '1962/39', 'Pentagon Papers and Sullivan'], ['1967/67', '1995/95-5841', 'Terry and Whren']];
  const TREAT = { o: 'overruling language', l: 'limited or superseded', q: 'questioned', d: 'distinguished', f: 'followed or reaffirmed', c: 'cited' };
  const norm = s => String(s).toLowerCase().replace(/[.’'‘]/g, '').replace(/[^a-z0-9]+/g, ' ').replace(/\bu s\b/g, 'us').trim();
  const cite = c => [window.LexCore.usCit(c), c.y].filter(Boolean).join(' · ');
  const href = (a, b) => hashFor('compare', { a: a || '', b: b || '' });
  const spin = t => `<p class="muted-line" role="status"><span class="spinner sm"></span> ${t}</p>`;
  let names = null, list = null;
  const ready = () => names ? Promise.resolve() : C.caseNames().then(S => { list = S.cases; names = new Map(list.map(c => [c.id, c])); });
  const cited = id => { const k = C.caseShard(id); return loadData('cited/' + k, 'CITED_' + k).then(D => D[id] || {}); };
  // the name a later opinion would use: the first party, or the other one when the first is a government
  const GOV = /^(united states|people|state|commonwealth|city|county|in re|ex parte|commissioner|secretary|attorney general|[a-z ]*board of)\b/i;
  const STATES = /^(alabama|alaska|arizona|arkansas|california|colorado|connecticut|delaware|florida|georgia|hawaii|idaho|illinois|indiana|iowa|kansas|kentucky|louisiana|maine|maryland|massachusetts|michigan|minnesota|mississippi|missouri|montana|nebraska|nevada|new (?:hampshire|jersey|mexico|york)|(?:north|south) (?:carolina|dakota)|ohio|oklahoma|oregon|pennsylvania|rhode island|tennessee|texas|utah|vermont|virginia|washington|west virginia|wisconsin|wyoming|district of columbia)$/i;
  function shortName(c) {
    const p = c.n.replace(/\s*\(\d\)$/, '').split(/ v\. /).map(s => s.trim()), gov = s => GOV.test(s) || STATES.test(s);
    let s = p[1] && gov(p[0]) && !gov(p[1]) ? p[1] : p[0];
    s = s.replace(/,? (et al\.?|inc\.?|ltd\.?|co\.?|corp\.?|company|corporation)\b.*$/i, '').split(',')[0];
    return s.length > 34 ? s.split(' ').slice(0, 3).join(' ') : s;
  }

  // ---- later decisions: the paragraphs that take up both cases
  function mentions(c) {
    const m = /^(\d+) U\.S\. (\d+)$/.exec(window.LexCore.usCit(c));
    const re = m && new RegExp('\\b' + m[1] + ' U\\. ?S\\.,? (?:(?:supra,? )?at (\\d{1,4})|(\\d{1,4}))\\b', 'g'), first = m && +m[2];
    const word = shortName(c).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const nm = word.length > 3 && new RegExp('\\b' + word + '\\b');
    return t => {
      if (nm && nm.test(t)) return true;
      if (re) { re.lastIndex = 0; let x; while ((x = re.exec(t))) if (x[2] ? +x[2] === first : +x[1] >= first && +x[1] < first + 120) return true; }
      return false;
    };
  }
  function together(d, a, b) {
    const A = mentions(a), B = mentions(b), out = [];
    d.ops.forEach((o, oi) => o.p.forEach(p => { if (A(p[0]) && B(p[0])) out.push([o, oi, p]); }));
    return out;
  }
  const KIND = { majority: 'Opinion of the Court', plurality: 'Plurality', percuriam: 'Per curiam', concurrence: 'Concurrence', dissent: 'Dissent', part: 'Concurring and dissenting in part' };
  const marked = (t, xs) => {
    const re = new RegExp('(' + xs.map(s => esc(s).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')', 'g');
    return esc(t).replace(re, '<mark>$1</mark>');
  };
  // a long paragraph is cut around the two names, at sentence ends
  function clip(t, xs) {
    if (t.length < 900) return t;
    const at = xs.map(s => t.indexOf(s)).filter(i => i >= 0), from = Math.max(0, Math.min(...at) - 260), to = Math.min(t.length, Math.max(...at) + 420);
    if (!at.length || to - from > 1500) return t.slice(0, 900).replace(/\s\S*$/, '') + ' …';
    const s = from ? t.slice(from).search(/[.?!]["”’)]* (?=[A-Z“"])/) : -1, start = from ? from + (s >= 0 && from + s < Math.min(...at) ? s + 2 : 0) : 0;
    const body = t.slice(start, to), e = to < t.length ? Math.max(body.lastIndexOf('. '), body.lastIndexOf('.” ')) : -1;
    return (start ? '… ' : '') + (e > body.length - 300 && start + e > Math.max(...at) ? body.slice(0, e + 1) : body).trim() + (to < t.length ? ' …' : '');
  }
  function showPassages(box, id, a, b) {
    box.innerHTML = spin('Reading the opinion…');
    window.LC_OPINION.data(id, { loadScriptOnce, loadData }).then(d => {
      const hits = together(d, a, b), xs = [shortName(a), shortName(b)];
      if (!box.isConnected) return;
      box.innerHTML = hits.length ? hits.slice(0, 3).map(([o, , p]) => {
        const pg = p[1] && p[1].length ? p[1][0][1] : '';
        return `<blockquote class="cmp2-q">${marked(clip(p[0], xs), xs)}<footer>${esc(KIND[o.k] || 'Opinion')}${pg ? ` · <a href="#/case/${esc(id)}?tab=opinion&pg=${esc(pg)}">p. ${esc(pg)}</a>` : ''}</footer></blockquote>`;
      }).join('') + (hits.length > 3 ? `<p class="muted-line">${hits.length - 3} more in <a href="#/case/${esc(id)}?tab=opinion">the opinion</a>.</p>` : '')
        : `<p class="muted-line">It cites both, but not in the same paragraph. <a href="#/case/${esc(id)}?tab=opinion">Read the opinion</a></p>`;
    }).catch(() => { box.innerHTML = '<p class="muted-line">The opinion text could not be loaded.</p>'; });
  }

  // ---- picker
  function picker(root, side, other, cur) {
    const lab = side === 'a' ? 'First case' : 'Second case';
    root.innerHTML = `<label for="cmp2-${side}">${lab}</label><input type="search" id="cmp2-${side}" class="input" autocomplete="off" placeholder="Name or citation" value="${cur ? esc(cur.n) : ''}"><div class="cmp2-hits" hidden></div>`;
    const input = root.querySelector('input'), hits = root.querySelector('.cmp2-hits');
    const close = () => { hits.hidden = true; };
    input.onfocus = () => input.select();
    input.oninput = () => {
      const q = norm(input.value), ws = q.split(' ');
      if (q.length < 2) return close();
      const got = [];
      for (const c of list) {
        if (!c.dec) continue;
        const k = c._k || (c._k = norm(c.n + ' ' + (c.cit || '') + ' ' + (c.y || '')));
        if (ws.every(w => k.includes(w))) got.push(c);
        if (got.length > 400) break;
      }
      got.sort((x, y) => (norm(y.n).startsWith(q) - norm(x.n).startsWith(q)) || ((y.con || 0) - (x.con || 0)) || (x.n.length - y.n.length));
      hits.innerHTML = got.slice(0, 8).map(c => `<a href="${esc(side === 'a' ? href(c.id, other) : href(other, c.id))}">${esc(c.n)} <small>${esc(cite(c))}</small></a>`).join('') || '<p>No case matches.</p>';
      hits.hidden = false;
    };
    input.onkeydown = e => {
      if (e.key === 'Escape') close();
      if (e.key === 'Enter') { e.preventDefault(); const l = hits.querySelector('a'); if (l && !hits.hidden) l.click(); }
      if (e.key === 'ArrowDown') { const l = hits.querySelector('a'); if (l && !hits.hidden) { e.preventDefault(); l.focus(); } }
    };
    root.addEventListener('focusout', () => setTimeout(() => { if (!root.contains(document.activeElement)) close(); }, 150));
  }

  // ---- one case's facts
  function gather(c) {
    const k = C.caseShard(c.id), dec = String(Math.floor((+c.y || 0) / 10) * 10), quiet = p => p.catch(() => null);
    return Promise.all([
      quiet(loadData('case/' + k, 'CASE_S_' + k)), quiet(C.casePart('votes', c.id)), quiet(C.casePart('issues', c.id)),
      quiet(loadData('case-doctrines/' + k[0], 'CASE_DOC_' + k[0])), quiet(cited(c.id)),
      quiet(loadScriptOnce(`data/passages/${dec}.js`)), quiet(C.casePart('sc-lower', c.id))
    ]).then(([S, V, I, D, X, , L]) => ({ c: { ...c, ...((S && S[c.id]) || {}), id: c.id }, V, v: V && V.c[c.id], I, i: I && I.c[c.id], d: (D && D[c.id]) || [], x: X || {}, p: (window.CASE_PASSAGES || {})[c.id] || {}, L, l: L && L.c[c.id] }));
  }
  const words = (r, id) => `“${esc(r[0])}”${r[3] ? ` <a class="cw-pg" href="#/case/${esc(id)}?tab=opinion&pg=${esc(r[3])}">p. ${esc(r[3])}</a>` : ''}`;
  const question = g => g.c.q ? `<p>${esc(g.c.q)}</p><small>Oyez</small>` : g.p.q ? `<p>${words(g.p.q[0], g.c.id)}</p><small>The Court’s words</small>` : '';
  const holding = g => g.c.h ? `<p>${esc(g.c.h)}</p><small>supremecourt.gov</small>` : g.p.h ? `<p>${words(g.p.h[0], g.c.id)}</p><small>The Court’s words</small>` : g.c.ds ? `<p>${esc(g.c.ds)}</p><small>Oyez</small>` : '';
  const seat = (g, j, f) => { const [n, id] = g.V.j[j], nm = n.replace(/,? (Jr\.|II)$/, '').split(' ').pop(); return `${id ? `<a href="#/justice/${esc(id)}" title="${esc(n)}">${esc(nm)}</a>` : esc(nm)}${f === 1 || f === 3 ? '*' : ''}`; };
  const vote = g => {
    const v = g.v;
    if (!v) return '';
    if (v[5]) return `<p><b>${v[0]}–${v[1]}</b>, evenly divided</p>`;
    return `<p><b>${v[0]}–${v[1]}</b></p>${v[2].length ? `<p class="cmp2-sit"><b>Majority</b> ${v[2].map(([j, f]) => seat(g, j, f)).join(', ')}</p>` : ''}${v[3].length ? `<p class="cmp2-sit"><b>Dissent</b> ${v[3].map(([j, f]) => seat(g, j, f)).join(', ')}</p>` : ''}`;
  };
  const issue = g => { const code = g.i && g.i[1]; return code && g.I.i[code] ? `<p><a href="#/issue/${esc(code)}">${esc(g.I.i[code].replace(/ \(.*$/, ''))}</a></p>` : ''; };
  const below = g => { const r = g.l; const d = r && g.L.disp[r[3]]; return d ? `<p>${esc(d[0].toUpperCase() + d.slice(1))}</p>` : ''; };

  // justices who sat in both, and whether each was on the same side
  function bench(A, B) {
    if (!A.v || !B.v || A.v[5] || B.v[5]) return '';
    const side = g => new Map([...g.v[2].map(([j]) => [j, 1]), ...g.v[3].map(([j]) => [j, 0])]), a = side(A), b = side(B);
    const both = [...a.keys()].filter(j => b.has(j));
    if (!both.length) return '';
    const w = s => s ? 'majority' : 'dissent';
    return `<section class="cmp2-sec"><h2>Justices who sat in both</h2><div class="table-wrap"><table class="cmp2-t"><thead><tr><th scope="col">Justice</th><th scope="col">${esc(shortName(A.c))}</th><th scope="col">${esc(shortName(B.c))}</th></tr></thead>
      <tbody>${both.map(j => { const [n, id] = A.V.j[j]; return `<tr><th scope="row">${id ? `<a href="#/justice/${esc(id)}">${esc(n)}</a>` : esc(n)}</th><td class="s${a.get(j)}">${w(a.get(j))}</td><td class="s${b.get(j)}">${w(b.get(j))}</td></tr>`; }).join('')}</tbody></table></div></section>`;
  }
  const row = (label, a, b, A, B) => a || b ? `<div class="cmp2-row"><h3>${label}</h3><div data-n="${esc(shortName(A.c))}">${a || '<p class="muted-line">Not on the site</p>'}</div><div data-n="${esc(shortName(B.c))}">${b || '<p class="muted-line">Not on the site</p>'}</div></div>` : '';
  const caseLi = (id, extra) => { const c = names.get(id); return c ? `<li><a class="t" href="#/case/${esc(id)}">${esc(c.n)}</a><div class="m">${esc(cite(c))}${extra || ''}</div></li>` : ''; };

  // how the later of the two treated the earlier one, from the citing list
  function treatment(old, late, el) {
    loadData('citator-index', 'CITATOR_INDEX').then(ix => (ix || []).includes(String(old.c.y)) ? loadScriptOnce(`data/citator/${old.c.y}.js`) : null).then(() => {
      const r = ((window.CITATOR || {})[old.c.id] || {}).l, x = r && r.find(l => l[0] === late.c.id);
      if (!x || !el.isConnected) return;
      const q = x[4];
      el.innerHTML += ` Treatment: <b>${TREAT[x[3]] || 'cited'}</b>, a label computed from the opinion’s wording.${q ? `<blockquote class="cmp2-q">${esc(q)}</blockquote>` : ''}`;
    }).catch(() => {});
  }

  function draw(out, A, B, live) {
    const a = A.c, b = B.c, na = shortName(a), nb = shortName(b);
    const [old, late] = String(a.dec) <= String(b.dec) ? [A, B] : [B, A];
    const direct = (late.x.c || []).includes(old.c.id);
    const inB = new Set(B.x.c || []), both = (A.x.c || []).filter(i => inB.has(i)), inBb = new Set(B.x.b || []), later = (A.x.b || []).filter(i => inBb.has(i) && i !== a.id && i !== b.id);
    const dA = new Map(A.d.map(r => [r[0], r])), docs = B.d.filter(r => dA.has(r[0]));
    const head = g => `<div><h2><a href="#/case/${esc(g.c.id)}">${esc(g.c.n)}</a></h2><p class="cmp2-meta">${g.c.cit ? esc(g.c.cit) + ' · ' : ''}${g.c.dec ? esc(fmtDate(g.c.dec)) : ''}</p></div>`;
    out.innerHTML = `<div class="cmp2-grid"><div class="cmp2-row cmp2-head"><span aria-hidden="true"></span>${head(A)}${head(B)}</div>
        ${row('Question', question(A), question(B), A, B)}${row('Holding', holding(A), holding(B), A, B)}${row('Vote', vote(A), vote(B), A, B)}
        ${row('Issue', issue(A), issue(B), A, B)}${row('Judgment below', below(A), below(B), A, B)}</div>
      <p class="muted-line cmp2-key">* wrote an opinion for that side.</p>
      <section class="cmp2-sec"><h2>How they connect</h2>
        <p id="cmp2-direct">${late.x.c || late.x.b ? (direct ? `<i>${esc(shortName(late.c))}</i> cites <i>${esc(shortName(old.c))}</i>.` : `<i>${esc(shortName(late.c))}</i> ${late.x.c ? `does not cite <i>${esc(shortName(old.c))}</i>` : 'has no opinion text here to check'}.`) : 'There is no opinion text here to check whether one cites the other.'}</p>
        <div id="cmp2-docs"></div></section>
      ${bench(A, B)}
      <section class="cmp2-sec"><h2>Later decisions that cite both <small>${fmt(later.length)}</small></h2>
        ${later.length ? `<ul class="cmp2-later">${later.map((i, k) => { const c = names.get(i); return c ? `<li${k >= 8 ? ' hidden' : ''}><a class="t" href="#/case/${esc(i)}">${esc(c.n)}</a> <small>${esc(cite(c))}</small> <button type="button" class="btn btn-ghost btn-sm" data-show="${esc(i)}" aria-expanded="false">Show where</button><div></div></li>` : ''; }).join('')}</ul>${later.length > 8 ? '<button type="button" class="btn btn-ghost btn-sm" data-all>Show all</button>' : ''}` : '<p class="muted-line">None among the opinions on the site.</p>'}</section>
      <section class="cmp2-sec"><h2>Cases both cite${A.x.c && B.x.c ? ` <small>${fmt(both.length)}</small>` : ''}</h2>
        ${both.length ? `<ul class="mini-list cmp2-both">${both.map(i => caseLi(i)).join('')}</ul>` : `<p class="muted-line">${A.x.c && B.x.c ? 'None.' : 'The text of one of these opinions isn’t here to check.'}</p>`}
        ${A.x.c && B.x.c ? `<p class="muted-line">${esc(na)} cites ${fmt(A.x.c.length)} Supreme Court decision${A.x.c.length === 1 ? '' : 's'}; ${esc(nb)} cites ${fmt(B.x.c.length)}. Citations in separate opinions count.</p>` : ''}</section>
      <p class="attrib">Citations are read from the opinions on the site. Votes and issues: Supreme Court Database (Spaeth et al.). Questions marked Oyez: oyez.org, <a href="https://creativecommons.org/licenses/by-nc/4.0/" target="_blank" rel="noopener">CC BY-NC 4.0</a>.</p>`;
    if (direct) treatment(old, late, out.querySelector('#cmp2-direct'));
    if (docs.length) loadData('doctrines-index', 'DOCTRINES_INDEX').then(X => {
      if (!live()) return;
      const by = new Map(X.d.map(d => [d[0], d]));
      out.querySelector('#cmp2-docs').innerHTML = `<p>Both are on ${docs.length === 1 ? 'this doctrine page' : 'these doctrine pages'}: ${docs.filter(r => by.has(r[0])).map(r => `<a href="#/doctrines/${esc(r[0])}">${esc(by.get(r[0])[1])}</a>`).join(', ')}.</p>`;
    }).catch(() => {});
    out.querySelectorAll('[data-show]').forEach(btn => {
      btn.onclick = () => {
        const box = btn.nextElementSibling, open = btn.getAttribute('aria-expanded') === 'true';
        btn.setAttribute('aria-expanded', String(!open)); btn.textContent = open ? 'Show where' : 'Hide';
        box.hidden = open;
        if (!open && !box.innerHTML) showPassages(box, btn.dataset.show, a, b);
      };
    });
    const all = out.querySelector('[data-all]');
    if (all) all.onclick = () => { out.querySelectorAll('.cmp2-later li[hidden]').forEach(l => { l.hidden = false; }); all.remove(); };
  }

  function view(params) {
    const ia = params.get('a') || '', ib = params.get('b') || '', here = location.hash, live = () => location.hash === here;
    app.innerHTML = `<div class="fade-in"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><span>Compare two cases</span></div>
      <h1>Compare two cases</h1><p>Put two Supreme Court decisions side by side: what each decided, who voted how, and the later decisions that read them together.</p></div>
      <section class="section cmp2"><div class="cmp2-pick"><div data-side="a"></div><div data-side="b"></div></div><div id="cmp2-out" aria-live="polite">${spin('Loading…')}</div></section></div>`;
    const out = document.getElementById('cmp2-out');
    Promise.all([ready(), loadData('op-index', 'OPINION_INDEX')]).then(() => {
      if (!live()) return;
      const a = names.get(ia), b = names.get(ib);
      picker(app.querySelector('[data-side="a"]'), 'a', ib, a);
      picker(app.querySelector('[data-side="b"]'), 'b', ia, b);
      if (!a || !b || a === b) {
        const one = a || b;
        out.innerHTML = `<p class="muted-line">${one ? `Choose a second case to set beside <b>${esc(one.n)}</b>.` : 'Choose two cases.'}</p><div id="cmp2-near"></div>
          ${one ? '' : `<div class="chip-row">${EX.filter(([x, y]) => names.has(x) && names.has(y)).map(([x, y, t]) => `<a class="chip" href="${esc(href(x, y))}">${esc(t)}</a>`).join('')}</div>`}`;
        if (one) mount(document.getElementById('cmp2-near'), one.id, live);
        return;
      }
      out.innerHTML = spin('Loading both cases…');
      return Promise.all([gather(a), gather(b)]).then(([A, B]) => { if (live()) draw(out, A, B, live); });
    }).catch(e => { if (live()) out.innerHTML = `<p class="muted-line">The comparison could not be loaded. ${esc(e.message)}</p>`; });
  }

  // "Often cited together" (case page, Citations tab; the compare page with one case chosen)
  function mount(el, id, live) {
    if (!el) return;
    Promise.all([ready(), cited(id)]).then(([, x]) => {
      const panels = [
        [x.t, 'Often cited together', 'Cases that later Supreme Court opinions cite in the same paragraph as this one. Cases cited everywhere are ranked lower.', n => `together in ${fmt(n)} later decision${n === 1 ? '' : 's'}`],
        [x.s, 'Cites the same cases', 'Supreme Court opinions that rely on many of the same decisions as this one. Decisions cited everywhere count for less.', n => `${fmt(n)} cases in common`],
      ].map(([list, name, title, say]) => [(list || []).filter(([i]) => names.has(i)), name, title, say]).filter(p => p[0].length);
      if (!panels.length || !el.isConnected || (live && !live())) return;
      const li = say => ([i, n], k) => { const c = names.get(i); return `<li${k >= 8 ? ' hidden' : ''}><a class="t" href="#/case/${esc(i)}">${esc(c.n)}</a><div class="m">${esc(cite(c))} · ${say(n)} · <a href="${esc(href(id, i))}" aria-label="Compare with ${esc(c.n)}">Compare</a></div></li>`; };
      el.innerHTML = panels.map(([rows, name, title, say]) => `<div class="panel"><h4 title="${esc(title)}">${name}</h4><ul class="mini-list cmp2-both">${rows.map(li(say)).join('')}</ul>${rows.length > 8 ? '<button type="button" class="btn btn-ghost btn-sm">Show all</button>' : ''}</div>`).join('');
      el.querySelectorAll('button').forEach(b => { b.onclick = () => { b.parentElement.querySelectorAll('li[hidden]').forEach(l => { l.hidden = false; }); b.remove(); }; });
    }).catch(() => {});
  }
  window.LexCompare = { view, mount, shortName, together };
})();
