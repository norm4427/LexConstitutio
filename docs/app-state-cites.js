/* State court citations: "661 S.W.2d 497", "247 Ga. 289", "2008 WY 126" -> the state decision on this site.
   Links in the opinion reader (app-opinion.js), the search box (app-search.js) and Check a brief (app-briefcheck-more.js).
   Data (scripts/build_state_cite_index.py): data/state-cites.js lists the reporters and which files each has; the files are on R2,
   site/state-cites/<reporter>-<ten volumes, or a year>.js: {"661|497": "mo/1983/1619317"}. */
(function () {
  'use strict';
  const RX = /\b(\d{1,4})([ -])([A-Z][A-Za-z.’' ]{0,22}?(?:\d(?:d|th)\.?)?)[ -](?:No\. )?(\d{1,6})\b(?!\d* ?(?:U\.S\.C|C\.F\.R))(?!\.\d)/g;
  // how some courts and older print write a reporter that CourtListener names otherwise
  const ALIAS = { wn: 'wash', wn2d: 'wash2d', wnapp: 'washapp', wnapp2d: 'washapp2d', past: 'pa', socar: 'sc', nocar: 'nc', sodak: 'sd', nodak: 'nd', nmex: 'nm', wvirginia: 'wva', atl: 'a',
    atl2d: 'a2d', pac: 'p', pac2d: 'p2d', okl: 'okla', oreg: 'or', oregon: 'or', cala: 'cal', calappsupp: 'calappsupp2d', ad: 'ad', mdapp: 'mdapp', njeq: 'njeq', oreapp: 'orapp', pasuperct: 'pasuper', okcrim: 'oklacrim' };
  let reps = null, ready = null;
  const core = () => window.LexCore;
  function load() {
    return ready || (ready = core().loadData('state-cites', 'STATE_CITE_REPS').then(D => {
      reps = new Map(Object.entries(D).map(([r, s]) => [r, s.split(',').map(x => x.split('-').map(Number))]));
    }).catch(e => { ready = null; throw e; }));
  }
  const bucket = vol => vol >= 1500 ? vol : Math.floor(vol / 10);
  const has = (rep, b) => (reps.get(rep) || []).some(([a, z = a]) => b >= a && b <= z);
  // a citation typed in the search box, in any case: "661 sw2d 497", "State v. McDonald, 661 S.W.2d 497 (Mo. 1983)"
  const LOOSE = /\b(\d{1,4})[ -]([a-z][a-z.’' ]{0,22}?(?:\d(?:d|th)\.?)?)[ -](\d{1,6})\b(?!\.\d)/gi;
  async function find(q) {
    if (!/\d\D+\d/.test(q)) return [];
    await load();
    const out = [];
    LOOSE.lastIndex = 0;
    for (let m; (m = LOOSE.exec(q));) {
      const raw = m[2], r = raw.toLowerCase().replace(/[^a-z0-9]/g, ''), rep = ALIAS[r] || r, b = bucket(+m[1]);
      // "in 12 or 5 states": a name without periods or a series number counts only when the citation is all there is
      if (!reps.has(rep) || !/[.\d]/.test(raw) && !/^[A-Z]/.test(raw) && m[0].length < q.trim().length || !has(rep, b)) { LOOSE.lastIndex = m.index + m[1].length; continue; }
      out.push({ key: `${+m[1]}|${+m[3]}`, file: `${rep}-${b}`, text: m[0] });
    }
    await fetchFiles(out.map(c => c.file));
    return out.map(c => [c, hit(c)]).filter(x => x[1]);
  }
  // what to show for "mo/1983/1619317": { n, c, d, court, state, flag, label, href }, null when its list can't load
  async function decision(to) {
    const [st, y, id] = to.split('/'), k = `${st}-${y.slice(0, 3)}0`, C = core(), v = `?v=${window.LC_VER || ''}`;
    window.STATE_IX = window.STATE_IX || {}; window.STATE_TREAT = window.STATE_TREAT || {};
    const [D] = await Promise.all([C.loadData('state-courts', 'STATE_COURTS'),
      window.STATE_IX[k] || C.loadScriptOnce(C.bulkUrl(`state-court-index/${k}.js`) + v), window.STATE_TREAT[k] || C.loadScriptOnce(C.bulkUrl(`state-treat/${k}.js`) + v).catch(() => {})]);
    const e = (window.STATE_IX[k] || []).find(x => String(x.i) === id), o = D.courts[st], t = (window.STATE_TREAT[k] || {})[id];
    return e && o ? { n: e.n, c: e.c || '', d: e.d, court: o.name, state: o.state, flag: t && t[0] !== 'g' ? t[0] : '', label: t ? t[1] : '', href: '#/state-court/' + to } : null;
  }
  // the citations in a text: [{ at, end, text, key: "661|497", file: "sw2d-66" }]; needs load()
  function scan(t) {
    const out = [];
    RX.lastIndex = 0;
    for (let m; (m = RX.exec(t));) {
      const raw = m[3];
      let rep = raw.toLowerCase().replace(/[^a-z0-9]/g, '');
      rep = ALIAS[rep] || rep;
      const vol = +m[1], b = bucket(vol);
      // "2 Me 14" is a citation, "in 12 Me 5" is not one worth guessing: a short name needs its period or its capitals
      if (!reps.has(rep) || rep.length <= 3 && !/\.|^[A-Z]{2}/.test(raw) || !has(rep, b)) { RX.lastIndex = m.index + m[1].length; continue; }
      out.push({ at: m.index, end: m.index + m[0].length, text: m[0], key: `${vol}|${+m[4]}`, file: `${rep}-${b}` });
    }
    return out;
  }
  const fetchFiles = fs => Promise.all([...new Set(fs)].filter(f => !(window.STATE_CITES || {})[f]).map(f =>
    core().loadScriptOnce(`${core().bulkUrl(`state-cites/${f}.js`)}?v=${window.LC_VER || ''}`).catch(() => {})));
  const hit = c => ((window.STATE_CITES || {})[c.file] || {})[c.key] || '';
  // [[citation, "mo/1983/1619317" or '']] of a text
  async function lookup(text, max = 60) {
    await load();
    const cs = scan(text).slice(0, max);
    await fetchFiles(cs.map(c => c.file));
    return cs.map(c => [c, hit(c)]);
  }
  // link the citations in an element's text; self: the decision shown ("mo/1983/1619317"), which needs no link to itself
  async function link(root, self) {
    await load();
    const found = [], w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, { acceptNode: n => n.parentElement.closest('a, button, mark') || n.data.length < 6 ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT });
    for (let n; (n = w.nextNode());) { const cs = scan(n.data); if (cs.length) found.push([n, cs]); }
    if (!found.length) return 0;
    const files = [...new Set(found.flatMap(([, cs]) => cs.map(c => c.file)))].slice(0, 150);
    let n = 0;
    for (let i = 0; i < files.length; i += 25) await fetchFiles(files.slice(i, i + 25));
    if (!root.isConnected) return 0;
    for (const [node, cs] of found) {
      const hs = cs.map(c => [c, hit(c)]).filter(([, to]) => to && to !== self);
      if (!hs.length || !node.isConnected) continue;
      const frag = document.createDocumentFragment(), t = node.data;
      let last = 0;
      for (const [c, to] of hs) {
        const a = document.createElement('a');
        a.className = 'op-cite op-st op-auto'; a.href = '#/state-court/' + to; a.textContent = c.text;
        frag.append(t.slice(last, c.at), a);
        last = c.end; n++;
      }
      frag.append(t.slice(last));
      node.replaceWith(frag);
    }
    return n;
  }
  window.LexStateCites = { lookup, link, find, decision, _scan: scan, _load: load };
})();
