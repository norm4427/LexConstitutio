/* Brief checker, third pass (window.LexBriefMore; app-research.js loads it after app-briefcheck.js on #/check):
   1) quotations followed by a court of appeals cite, by the Constitution, or by "Id.", compared with that source's text
      ("Id." is the authority cited last before the quotation);
   2) U.S. Code sections and regulations looked up: the heading when the section exists, a warning when it doesn't or when the
      Code lists it as repealed, omitted or renumbered;
   3) state supreme court cites, matched to the constitutional decisions on the site (site/state-court-index/ on R2).
   Everything runs in the browser; the pasted text is not sent anywhere. Pure helpers are exported as _test. */
(function () {
  'use strict';
  if (window.LexBriefMore) return;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const norm = s => String(s).replace(/\s+/g, ' ').trim();
  const T = () => window.LexBriefCheck._test, SRC = () => window.LexWriterSources;
  const cut = s => esc(s.length > 160 ? s.slice(0, 157) + '…' : s);

  /* ------------------------------------------------------------ what the text cites, in order */
  const US = /\b(\d{1,3})\s+U\.\s?S\.\s+(?:(\d{1,4})(?:,\s*(\d{1,4}))?|at\s+(\d{1,4}))/g;
  const FED = /\b(\d{1,4})\s+(F\.\s?App['’]x|F\.\s?(?:2d|3d|4th))\s+(?:(\d{1,5})(?:,\s*(\d{1,5}))?|at\s+(\d{1,5}))(?:[^()]{0,20}\(([^)]{3,40})\))?/g;
  const CONST = /\bU\.\s?S\.\s+Const\.\s+((?:art|amend)\.\s*[IVXL]+(?:,\s*§\s*\d+)?(?:,\s*cl\.\s*\d+)?|pmbl\.)/gi;
  const ID = /\b[Ii]d\.(?:\s+at\s+(\d{1,5}))?/g;
  function cites(text) {
    const out = [];
    for (const m of text.matchAll(US)) out.push({ at: m.index, end: m.index + m[0].length, k: 'us', vol: +m[1], page: m[2] ? +m[2] : null, pin: m[3] || m[4] ? +(m[3] || m[4]) : null, cite: norm(m[0]) });
    for (const m of text.matchAll(FED)) out.push({ at: m.index, end: m.index + m[0].length, k: 'fed', vol: m[1], rep: m[2].replace(/\s+/g, ' '), page: m[3] ? +m[3] : null, pin: m[4] || m[5] ? +(m[4] || m[5]) : null, paren: m[6] || '', cite: norm(m[0]) });
    for (const m of text.matchAll(CONST)) out.push({ at: m.index, end: m.index + m[0].length, k: 'const', prov: norm(m[1]), cite: norm(m[0]) });
    for (const m of text.matchAll(ID)) out.push({ at: m.index, end: m.index + m[0].length, k: 'id', pin: m[1] ? +m[1] : null, cite: norm(m[0]) });
    out.sort((a, b) => a.at - b.at);
    // "Id." stands for the authority before it; a short form ("804 F.3d at 291") for the full cite in the same volume
    let last = null; const full = {};
    for (const c of out) {
      if (c.k === 'id') { c.of = last; continue; }
      if (c.k === 'fed') { const key = c.vol + ' ' + c.rep.replace(/\s/g, ''); if (c.page != null) full[key] = c; else c.of = full[key] || null; }
      last = c.of || c;
    }
    return out;
  }
  // each quotation and the cite that follows it within 250 characters, before the next quotation
  function quotes(text, C) {
    const qs = [...text.matchAll(/[“"]([^“”"]{20,1500}?)[”"]/g)], out = [];
    qs.forEach((m, k) => {
      const end = m.index + m[0].length, stop = Math.min(end + 250, k + 1 < qs.length ? qs[k + 1].index : text.length);
      const c = C.find(x => x.at >= end && x.at < stop); if (!c || !T().fragments(m[1]).length) return;
      const src = c.k === 'id' || c.of ? c.of : c;
      if (!src || c.k === 'us') return;   // U.S. Reports cites are checked in app-briefcheck.js
      out.push({ q: norm(m[1]), c, src, pin: c.pin, sig: T().signal(text, m.index, c.end) });
    });
    return out;
  }
  const CFR = /\b(\d{1,2})\s+C\.?\s?F\.?\s?R\.?\s*(?:§§?|pts?\.|parts?)?\s*(\d+[a-z]?(?:\.\d+[a-z]?(?:-\d+)*)?)/gi;
  function regs(text) { const m = new Map(); for (const x of text.matchAll(CFR)) { const k = x[1] + '/' + x[2]; const r = m.get(k) || { tt: x[1], s: x[2], n: 0 }; r.n++; m.set(k, r); } return [...m.values()]; }
  // state reporters: {"Ill. 2d": "il", ...} from data/state-courts.js; "Mass. 123 (1990)" with its year
  function stateCites(text, SC) {
    const reps = []; for (const [st, c] of Object.entries((SC && SC.courts) || {})) for (const r of c.rep || []) reps.push([r, st]);
    reps.sort((a, b) => b[0].length - a[0].length);
    const out = [], seen = new Set(), e = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/ /g, '\\s?');
    if (!reps.length) return out;
    const rx = new RegExp(`\\b(\\d{1,3})\\s+(${reps.map(r => e(r[0])).join('|')})\\s+(\\d{1,4})(?=[\\s,;.(])(?:[^()]{0,60}\\((?:[^)]{0,20}?)(\\d{4})\\))?`, 'g');
    for (const m of text.matchAll(rx)) {
      const rep = reps.find(r => new RegExp('^' + e(r[0]) + '$').test(m[2])), cite = `${m[1]} ${rep[0]} ${m[3]}`;
      if (seen.has(cite)) continue; seen.add(cite);
      out.push({ st: rep[1], cite, year: m[4] ? +m[4] : null });
    }
    return out;
  }

  /* ------------------------------------------------------------ drawing */
  async function fedCase(src) {
    const p = T().parseLower({ cite: `${src.vol} ${src.rep} ${src.page} (${src.paren})`, shown: '' }); if (!p || !p.key) return null;
    const load = f => window.LexCore.loadScriptOnce(f).catch(() => null);
    await load('data/circuit-cites/' + p.key + '.js');
    const h = T().lookupLower(p, window.CIRCUIT_CITES || {}); if (!h || !h.exact) return null;
    await load('data/circuit-index/' + h.fy + '.js');
    const e = ((window.CIRCUIT_IX || {})[h.fy] || [])[h.ei]; if (!e) return null;
    const id = `${h.fy.split('-')[0]}/${(e.d || '').slice(0, 4)}/${e.i}`;
    await load('https://opinions.lexconstitutio.com/circuit/op/' + id + '.js');
    const d = (window.OPINIONS || {})['c/' + e.i] || null;
    return { name: e.n, href: '#/circuit/' + id + '?tab=opinion', d, failed: !d };
  }
  async function usCase(src, I) {
    let e = src.page != null ? I.byCite.get(`${src.vol} U.S. ${src.page}`) : null;
    if (!e) return null;
    const ix = await window.LexCore.loadData('op-index', 'OPINION_INDEX').catch(() => null) || {}, id = e[0], file = id.replace('/', '_') + '.js';
    const f = (ix.ids || []).includes(id) ? 'data/op/' + file : (ix.r2 || []).includes(id) ? ix.base + file : '';
    if (f) await window.LexCore.loadScriptOnce(f).catch(() => null);
    const d = (window.OPINIONS || {})[id] || null;
    return { name: e[1], href: '#/case/' + id + '?tab=opinion', d, failed: !!f && !d };
  }
  async function quoteRows(Q, I) {
    const rows = [];
    for (const x of Q) {
      if (x.src.k === 'const') {
        const t = SRC().typed('U.S. Const. ' + x.src.prov), ps = t ? await SRC().constText(t.x) : [];
        const r = ps.length ? T().matchQuote({ ops: [{ p: ps.map(p => [p]) }] }, x.q) : { status: 'none' };
        rows.push({ x, r, name: 'U.S. Const. ' + x.src.prov, href: t ? SRC().href(t.x) : '' }); continue;
      }
      const c = await (x.src.k === 'fed' ? fedCase(x.src) : usCase(x.src, I)).catch(() => null);
      if (!c) { rows.push({ x, r: { status: 'none' }, name: x.src.cite, href: '' }); continue; }
      const r = c.d && c.d.ops && c.d.ops.length ? T().matchQuote(c.d, x.q, x.sig) : { status: c.failed ? 'failed' : 'none' };
      r.label = T().mislabeled(r, x.sig);
      // the page is compared only when the opinion is paged like the cite
      const paged = r.page && x.src.page != null && +r.page >= x.src.page && +r.page < x.src.page + 400;
      if (!paged) r.page = null;
      if (r.status === 'found' && paged && x.pin != null && !r.note && +r.page !== x.pin) r.off = true;
      rows.push({ x, r, name: c.name, href: c.href });
    }
    return rows;
  }
  const say = ({ x, r }) => r.status === 'found' ? (r.off ? `<b class="bc-warn">Found on page ${esc(r.page)}, but cited at ${x.pin}.</b>` : `Found${r.note ? ' in footnote ' + esc(r.note) : r.page ? ' on page ' + esc(r.page) : ''}${r.k && !r.label && T().partOf(r) ? `, in ${esc(T().partOf(r))}` : ''}.${r.label ? ` <b class="bc-warn">${esc(r.label)}</b>` : ''}`)
    : r.status === 'partial' ? `<b class="bc-warn">Only ${r.found} of ${r.of} parts match.</b> Check the wording between the ellipses or brackets.`
      : r.status === 'missing' ? '<b class="bc-bad-t">Not found there.</b> The wording may differ, or it may come from another source.' : r.status === 'failed' ? '<b class="bc-warn">Not checked: the opinion didn’t load.</b> Check the brief again.' : 'The text isn’t on this site, so check this one yourself.';

  async function mount(el, text, I, ctx) {
    const C = cites(text), Q = quotes(text, C), U = T().uscCites(text), R = regs(text);
    el.innerHTML = '<div id="bm-q"></div><div id="bm-st"></div><div id="bm-r"></div>';
    const q = s => el.querySelector(s);
    if (Q.length) {
      q('#bm-q').innerHTML = `<h2 class="rc-h">Quotations from other sources</h2><p class="muted-line">Checking ${Q.length}…</p>`;
      quoteRows(Q, I).then(rows => {
        if (!ctx.alive()) return;
        const bad = r => r.status === 'missing' || r.status === 'partial' || r.off || r.label, n = rows.filter(x => bad(x.r)).length;
        q('#bm-q').innerHTML = `<h2 class="rc-h">Quotations from other sources</h2><p class="muted-line">Quotations followed by a court of appeals cite, the Constitution or “Id.” ${n ? `<b>${n}</b> need a look.` : 'No problems found.'}</p>
          <ul class="mini-list rc-un bc-list">${rows.map(w => `<li class="${bad(w.r) ? 'bc-bad' : ''}"><span class="t">“${cut(w.x.q)}”</span><div class="m">${w.href ? `<a href="${esc(w.href)}">${esc(w.name)}</a>` : esc(w.name)}${w.name === w.x.c.cite ? '' : ', ' + esc(w.x.c.k === 'id' ? 'cited as “' + w.x.c.cite + (/\.$/.test(w.x.c.cite) ? '”' : '.”') : w.x.c.cite + (/\.$/.test(w.x.c.cite) ? '' : '.'))}${w.name === w.x.c.cite ? '.' : ''} ${say(w)}</div></li>`).join('')}</ul>`;
      });
    }
    // sections: the U.S. Code list app-briefcheck.js drew is redrawn with headings
    if (U.length) Promise.all(U.slice(0, 80).map(u => SRC().uscHead({ tt: u.title, s: u.sec }).then(h => [u, h]))).then(rows => {
      const box = document.getElementById('bc-usc'); if (!ctx.alive() || !box) return;
      const bad = rows.filter(([, h]) => h === null || (h && h.st)).length;
      box.innerHTML = `<h2 class="rc-h">U.S. Code sections</h2><p class="muted-line">${bad ? `<b>${bad}</b> to check. ` : ''}Linked to the code reader on this site. Check the version in force on the date that matters.</p>
        <ul class="mini-list rc-un bc-list">${rows.map(([u, h]) => `<li class="${h === null || (h && h.st) ? 'bc-bad' : ''}"><a class="t" href="#/code/${esc(u.title)}/${esc(u.sec)}">${esc(u.title)} U.S.C. § ${esc(u.sec)}</a>${u.n > 1 ? ` <span class="m">×${u.n}</span>` : ''}
          <div class="m">${h === null ? `<b class="bc-warn">Title ${esc(u.title)} has no § ${esc(u.sec)} in the current Code.</b> Check the number.` : h ? (h.st ? `<b class="bc-warn">The Code lists this section as ${esc(h.st)}.</b> ` : '') + esc(h.h) : ''}</div></li>`).join('')}</ul>`;
    });
    if (R.length) Promise.all(R.slice(0, 60).map(r => SRC().cfrHead({ tt: r.tt, s: r.s, pt: /\./.test(r.s) ? 0 : 1 }).then(h => [r, h]))).then(rows => {
      if (!ctx.alive()) return;
      const bad = rows.filter(([, h]) => !h).length;
      q('#bm-r').innerHTML = `<h2 class="rc-h">Regulations</h2><p class="muted-line">${bad ? `<b>${bad}</b> not found in the current Code of Federal Regulations: check the number, or whether the section was removed.` : 'Every one is in the current Code of Federal Regulations.'}</p>
        <ul class="mini-list rc-un bc-list">${rows.map(([r, h]) => { const sec = /\./.test(r.s); return `<li class="${h ? '' : 'bc-bad'}"><a class="t" href="${esc(SRC().href({ k: 'r', tt: r.tt, s: r.s, pt: sec ? 0 : 1 }))}">${esc(r.tt)} C.F.R. ${sec ? '§' : 'pt.'} ${esc(r.s)}</a>${r.n > 1 ? ` <span class="m">×${r.n}</span>` : ''}<div class="m">${h ? esc(h.h) : '<b class="bc-warn">Not found.</b>'}</div></li>`; }).join('')}</ul>`;
    });
    window.LexCore.loadData('state-courts', 'STATE_COURTS').then(SC => {
      const S = stateCites(text, SC).slice(0, 40); if (!S.length) return null;
      const files = [...new Set(S.filter(s => s.year).map(s => `${s.st}-${s.year - s.year % 10}`))];
      return Promise.all(files.map(f => window.LexCore.loadScriptOnce(window.LexCore.bulkUrl('state-court-index/' + f + '.js')).catch(() => null))).then(() => {
        if (!ctx.alive()) return;
        const IX = window.STATE_IX || {};
        const rows = S.map(s => ({ s, e: s.year && (IX[`${s.st}-${s.year - s.year % 10}`] || []).find(e => e.c === s.cite || String(e.c || '').split(/;\s*/).includes(s.cite)) })), n = rows.filter(r => r.e).length;
        q('#bm-st').innerHTML = `<h2 class="rc-h">State court cases</h2><p class="muted-line">${n} of ${rows.length} matched to a state court decision here. The site holds decisions on constitutional questions, so one it lacks may still be right.</p>
          <ul class="mini-list rc-un bc-list">${rows.map(({ s, e }) => `<li><span class="t">${esc(s.cite)}</span><div class="m">${e ? `<a href="#/state-court/${esc(s.st)}/${esc((e.d || '').slice(0, 4))}/${esc(e.i)}">${esc(e.n)}</a> · ${esc((SC.courts[s.st] || {}).name || '')} · ${esc((e.d || '').slice(0, 4))}${s.year && e.d && +e.d.slice(0, 4) !== s.year ? ` <b class="bc-warn">Cited as ${s.year}.</b>` : ''}` : s.year ? 'Not among the decisions on this site.' : 'No year follows this cite, so it was not looked up.'}</div></li>`).join('')}</ul>`;
      });
    }).catch(() => {});
  }
  window.LexBriefMore = { mount, _test: { cites, quotes, regs, stateCites } };
})();
