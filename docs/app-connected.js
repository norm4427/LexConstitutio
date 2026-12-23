/* "Connected": the shared panel that shows what else on the site turns on a record. Loaded on demand by the record pages:
     LexConnected.mount(el, 'case' | 'usc' | 'cfr', id)    one record
     LexConnected.act(el, ['42/2000e', ...])               an act of Congress, from its Code sections
   Data: data/cx/ (scripts/build_connected.py), one row per link as [address, label, note], grouped by kind. The element stays
   hidden when nothing is connected. Options: { skip: ['split'] } leaves out a kind the page already shows. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { esc, fmt } = C;
  const SHOW = 4;
  // kind, heading, what a link here means
  const KINDS = [
    ['clause', 'Clauses of the Constitution', 'The Annotated Constitution lists it under these clauses'],
    ['split', 'Circuit splits', 'Questions on which the courts of appeals disagree; the questions are summarized by AI'],
    ['map', 'Doctrine maps', 'Doctrine pages that take the decision apart'],
    ['issue', 'Statutes, by issue', 'Notes of decisions that file it under these issues'],
    ['defined', 'Words it defines', 'Words and phrases its opinions define'],
    ['states', '50-state surveys', 'What each state’s law says on the question it decided'],
    ['rights', 'Your rights', 'Everyday questions it answers'],
    ['crs', 'Reports to Congress', 'Congressional Research Service reports that cite it'],
    ['agency', 'Agency decisions', 'Decisions of federal agencies that cite it'],
    ['sregs', 'State regulations', 'State agency rules that cite it'],
    ['doj', 'Justice Department opinions', 'Office of Legal Counsel and Attorney General opinions that cite it']];
  // the file a case's rows are in: the first hex digit of the FNV-1a hash of its id, as in app.js caseShard
  const shard = id => { let h = 0x811c9dc5; for (let i = 0; i < id.length; i++) { h ^= id.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return (h % 256).toString(16).padStart(2, '0')[0]; };
  const fileFor = (kind, id) => kind === 'case' ? 'case-' + shard(id) : kind === 'usc' ? 'usc-' + id.split('/')[0] : kind;
  const load = name => C.loadData('cx/' + name, 'CX_' + name.replace(/-/g, '_')).catch(() => ({}));

  const li = ([href, label, note]) => `<li><a class="t" href="${esc(href)}">${esc(label)}</a>${note ? `<div class="m">${esc(note)}</div>` : ''}</li>`;
  function html(R, skip) {
    const cols = KINDS.filter(([k]) => R[k] && R[k].length && !(skip || []).includes(k)).map(([k, h, tip]) => {
      const rows = R[k], n = R['n_' + k] || rows.length, more = rows.length - SHOW;
      return `<div class="cx-k"><h3 title="${esc(tip)}">${esc(h)} <small>${fmt(n)}</small></h3><ul class="mini-list">${rows.slice(0, SHOW).map(li).join('')}</ul>
        ${more > 0 && R.all && (k === 'agency' || k === 'sregs') ? `<p class="cx-all"><a class="link-arrow" href="${esc(R.all)}?g=${k === 'agency' ? 'a' : 's'}">All ${fmt(n)} →</a></p>`
        : more > 0 ? `<details class="cx-more"><summary>${more} more${n > rows.length ? ` of the ${fmt(n)}` : ''}</summary><ul class="mini-list">${rows.slice(SHOW).map(li).join('')}</ul></details>` : ''}</div>`;
    });
    return cols.length ? `<h2>Connected</h2><div class="cx-grid">${cols.join('')}</div>` : '';
  }
  function draw(el, R, opt) {
    const h = R ? html(R, opt && opt.skip) : '';
    if (!el.isConnected || !h) return false;
    el.classList.add('cx');
    el.innerHTML = h;
    el.hidden = false;
    return true;
  }
  // agency decisions and state regulations come from the weekly citation lists (app-admin-search.js), after the rest
  const admin = key => C.loadScriptOnce(window.lcUrl('app-admin-search.js')).then(() => window.LexAdmin.connected(key)).catch(() => null);
  // the issues under a statute that a case is filed under (data/issue-index.js, scripts/build_issue_index.py)
  const issues = id => C.casePart('notes', id).then(X => X[id] ? C.loadScriptOnce('app-plain.js').then(() => X[id].map(([k, i, t, law]) =>
    [window.LexPlain.issueHref({ k, i }), t, `${law}, ${window.LexPlain.secName(k)}`])) : []).catch(() => []);
  // the words its opinions define (scripts/build_defined_words.py)
  const defined = id => C.casePart('defined', id).then(X => (X[id] || []).map(w => [C.hashFor('defined', { w }), `“${w}”`, ''])).catch(() => []);
  const mount = (el, kind, id, opt) => el ? Promise.all([load(fileFor(kind, id)), ...(kind === 'case' ? [issues(id), defined(id)] : [])]).then(([D, iss = [], words = []]) => {
    const R = iss.length || words.length ? { ...(D && D[id]), issue: iss, defined: words } : D && D[id], drawn = draw(el, R, opt);
    return admin(`${kind}/${id}`).then(A => A && (A.agency || A.sregs) ? draw(el, { ...R, ...A }, opt) : drawn);
  }) : Promise.resolve(false);

  // an act: the links of its sections together, those that reach the most of its sections first
  function merge(list) {
    const out = {};
    for (const R of list) for (const [k] of KINDS) for (const r of (R && R[k]) || []) {
      const g = out[k] || (out[k] = new Map()), x = g.get(r[0]);
      if (x) x.n++; else g.set(r[0], { r: [r[0], r[1], (r[2] || '').replace(/; cites it \d+ times$/, '')], n: 1 });
    }
    return Object.fromEntries(Object.entries(out).map(([k, g]) => [k, [...g.values()].sort((a, b) => b.n - a.n)
      .map(x => x.n > 1 && (k === 'crs' || k === 'doj') ? [x.r[0], x.r[1], [x.r[2], `cites ${x.n} of its sections`].filter(Boolean).join('; ')] : x.r)]));
  }
  function act(el, secs, opt) {
    if (!el || !secs.length) return Promise.resolve(false);
    const titles = [...new Set(secs.map(s => s.split('/')[0]))].slice(0, 8);
    return Promise.all(titles.map(t => load('usc-' + t).then(D => secs.filter(s => s.startsWith(t + '/')).map(s => D && D[s]).filter(Boolean)))).then(L => draw(el, merge([].concat(...L)), opt));
  }
  window.LexConnected = { mount, act, _test: { html, merge, shard, fileFor } };
})();
