/* Brief checker, second pass (loaded by app-research.js after the table of authorities is drawn on #/check):
   1) pin cites: "521 U.S. 702, 720-21" and "410 U.S. at 153" checked against where each case starts and the next case begins;
   2) court of appeals cites (F.2d, F.3d, F.4th, F. App'x, F. Supp.) looked up in data/circuit-cites/<reporter>.js
      (scripts/build_circuit_cites.py) and then in the court's own index file, with the case name, court and year compared;
   3) quotations: each quoted passage followed by a Supreme Court cite is searched for in that opinion's text (data/op, or
      the R2 copy when OPINION_INDEX lists it), with the page it sits on compared to the pin cite;
   4) U.S. Code sections linked to #/code.
   Everything runs in the browser. Pure helpers are exported as LexBriefCheck._test for the tests. */
(function () {
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n).toLocaleString('en-US');
  const norm = s => String(s).replace(/\s+/g, ' ').trim();

  /* ------------------------------------------------------------ 1) pin cites */
  // Sorted first pages per U.S. volume, from the case index the checker already built (I.vol: vol -> [[page, entry]]).
  function volStarts(I) {
    if (I._starts) return I._starts;
    const m = new Map();
    for (const [v, l] of I.vol) m.set(v, [...new Set(l.map(x => x[0]))].sort((a, b) => a - b));
    return (I._starts = m);
  }
  // "720-21" -> 721; "1001-03" -> 1003
  function expandEnd(pin, end) {
    if (end == null || end === '') return null;
    let e = +end;
    if (e >= pin) return e;
    const p = 10 ** String(end).length;
    e = pin - (pin % p) + e;
    return e < pin ? e + p : e;
  }
  const FULL_PIN = /\b(\d{1,3})\s+U\.\s?S\.\s+(\d{1,4}),\s*(\d{1,4})(?:\s*[–-]\s*(\d{1,4}))?(?![\d.]|\s+U\.)/g;
  const AT_PIN = /\b(\d{1,3})\s+U\.\s?S\.,?\s+at\s+(\d{1,4})(?:\s*[–-]\s*(\d{1,4}))?/g;
  function pinIssues(text, I) {
    const S = volStarts(I), out = [];
    let checked = 0;
    const cited = new Map();   // vol -> Set of first pages cited in full in this text
    for (const m of text.matchAll(FULL_PIN)) {
      const vol = +m[1], first = +m[2], pin = +m[3], end = expandEnd(pin, m[4]);
      const e = I.byCite.get(vol + ' U.S. ' + first);
      if (!cited.has(vol)) cited.set(vol, new Set());
      cited.get(vol).add(first);
      if (!e) continue;
      checked++;
      const starts = S.get(vol) || [], next = starts.find(p => p > first);
      const cite = norm(m[0]);
      if (pin < first) out.push({ cite, e, why: `Page ${pin} comes before the first page of ${e[1]} (${first}).` });
      else if (next && pin > next) out.push({ cite, e, why: `Page ${pin} is past the end of ${e[1]}: the next case in volume ${vol} begins at page ${next}.` });
      else if (end != null && end < pin) out.push({ cite, e, why: `The page range ${m[3]}–${m[4]} runs backward.` });
      else if (end != null && next && end > next) out.push({ cite, e, why: `The range ends at page ${end}, past the end of ${e[1]} (the next case begins at page ${next}).` });
    }
    for (const m of text.matchAll(AT_PIN)) {
      const vol = +m[1], pin = +m[2], starts = S.get(vol);
      if (!starts) continue;
      checked++;
      let first = null; for (const p of starts) { if (p <= pin) first = p; else break; }
      const mine = cited.get(vol);
      if (!mine || !mine.size) continue;   // no full cite from this volume to compare with
      if (first != null && !mine.has(first)) {
        const own = [...mine].filter(p => p <= pin).sort((a, b) => b - a)[0];
        const e = I.byCite.get(vol + ' U.S. ' + first), o = own != null && I.byCite.get(vol + ' U.S. ' + own);
        if (e) out.push({ cite: norm(m[0]), e, why: `Page ${pin} of volume ${vol} falls in ${e[1]} (starting at ${first})` + (o ? `, not in ${o[1]}, which you cite at ${vol} U.S. ${own}.` : ', which the text does not cite in full.') });
      }
    }
    return { checked, issues: out };
  }

  /* ------------------------------------------------------------ 2) court of appeals cites */
  const REP = [[/^F\.\s?App['’]x$/, 'fappx'], [/^F\.\s?Supp\.\s?3d$/, 'fsupp3d'], [/^F\.\s?Supp\.\s?2d$/, 'fsupp2d'], [/^F\.\s?4th$/, 'f4th'], [/^F\.\s?3d$/, 'f3d'], [/^F\.\s?2d$/, 'f2d']];
  const REP_LABEL = { fappx: "F. App'x", fsupp3d: 'F. Supp. 3d', fsupp2d: 'F. Supp. 2d', f4th: 'F.4th', f3d: 'F.3d', f2d: 'F.2d' };
  const COURT = { ca1: '1st Cir.', ca2: '2d Cir.', ca3: '3d Cir.', ca4: '4th Cir.', ca5: '5th Cir.', ca6: '6th Cir.', ca7: '7th Cir.', ca8: '8th Cir.', ca9: '9th Cir.', ca10: '10th Cir.', ca11: '11th Cir.', cadc: 'D.C. Cir.', cafc: 'Fed. Cir.' };
  // "1st Cir." / "1st. Cir." / "First Circuit" -> ca1
  function courtFrom(paren) {
    const s = (paren || '').replace(/\s+/g, ' ');
    if (/D\.\s?C\.\s?Cir/.test(s)) return 'cadc';
    if (/Fed\.\s?Cir/.test(s)) return 'cafc';
    const m = /\b(\d{1,2})(?:st|nd|d|rd|th)\.?\s?Cir/.exec(s);
    return m ? 'ca' + (+m[1]) : null;
  }
  function parseLower(l) {
    const m = /^(\d{1,4})\s+(F\.\s?App['’]x|F\.\s?Supp\.(?:\s?[23]d)?|F\.\s?(?:2d|3d|4th)|F\.)\s+(\d{1,5})(?:\s*,\s*(\d{1,5})(?:\s*[–-]\s*(\d{1,5}))?)?\s*(?:\(([^)]*)\))?/.exec(l.cite);
    if (!m) return null;
    const rep = REP.find(([rx]) => rx.test(m[2]));
    const yr = m[6] && /(\d{4})\s*$/.exec(m[6]);
    return { shown: l.shown, cite: l.cite, vol: m[1], key: rep ? rep[1] : null, page: +m[3], pin: m[4] ? +m[4] : null, court: courtFrom(m[6]), year: yr ? +yr[1] : null };
  }
  function lookupLower(p, CC) {
    const R = p.key && CC && CC[p.key];
    if (!R) return null;
    const vol = R.v[p.vol] || [];
    const hit = vol.find(x => x[0] === p.page);
    if (hit) return { fy: R.f[hit[1]], ei: hit[2], exact: true };
    // the cite points inside a case that starts earlier (a pin cite given as the first page)
    let before = null; for (const x of vol) { if (x[0] < p.page) before = x; else break; }
    if (before && p.page - before[0] < 40) return { fy: R.f[before[1]], ei: before[2], exact: false, start: before[0] };
    return null;
  }
  const courtId = c => /^D\.C\./.test(c) ? 'cadc' : /^Fed/.test(c) ? 'cafc' : 'ca' + parseInt(c, 10);
  const party = s => (String(s || '').toLowerCase().replace(/’/g, "'").split(/\s+v\.?\s+/)[0].match(/[a-z0-9]{3,}/g) || []).filter(w => !['the', 'united', 'states', 'inc', 'corp', 'company', 'america', 'and', 'county', 'city', 'state', 'people', 'matter'].includes(w));
  function compareLower(p, hit, e) {
    const court = hit.fy.split('-')[0], year = (e.d || '').slice(0, 4), notes = [];
    if (!hit.exact) notes.push(`${p.vol} ${REP_LABEL[p.key]} ${p.page} is not a first page here; the case that starts before it, at page ${hit.start}, is ${e.n}.`);
    if (p.shown) {
      const a = party(p.shown), b = new Set(party(e.n).concat(party((e.n || '').split(/\s+v\.?\s+/)[1] || '')));
      if (a.length && b.size && !a.some(w => b.has(w))) notes.push(`The text names “${p.shown}”, but this citation is ${e.n}.`);
    }
    if (p.court && p.court !== court) notes.push(`Cited as ${COURT[p.court] || p.court}, but the decision is from the ${COURT[court] || court}.`);
    if (p.year && year && Math.abs(p.year - +year) > 0) notes.push(`Cited as ${p.year}, but the decision is dated ${year}.`);
    if (p.pin != null && hit.exact && p.pin < p.page) notes.push(`Pin page ${p.pin} comes before the first page (${p.page}).`);
    return { court, year, notes };
  }

  /* ------------------------------------------------------------ 3) quotations */
  // Letters and digits only, lowercased, single spaces; map[i] is the index in the source string of output char i.
  function squash(s) {
    let out = '', map = [], sp = true;
    for (let i = 0; i < s.length; i++) {
      const c = s[i];
      if (/[\p{L}\p{N}]/u.test(c)) { out += c.toLowerCase(); map.push(i); sp = false; }
      else if (!sp) { out += ' '; map.push(i); sp = true; }
    }
    if (out.endsWith(' ')) { out = out.slice(0, -1); map.pop(); }
    return { s: out, map };
  }
  // A quotation broken at ellipses and bracketed alterations; pieces of fewer than 3 words are dropped.
  function fragments(q) {
    return q.split(/\s*(?:\.\s?\.\s?\.|…)\s*|\[[^\]]{0,40}\]/).map(x => squash(x).s).filter(x => x.split(' ').length >= 3);
  }
  const QUOTE_RX = /[“"]([^“”"]{20,1500}?)[”"]/g;
  const AFTER_RX = /\b(\d{1,3})\s+U\.\s?S\.\s+(?:(\d{1,4})(?:,\s*(\d{1,4}))?|at\s+(\d{1,4}))/;
  // Whose opinion the brief says it quotes: "(Scalia, J., dissenting)" after the cite, or "in dissent" in the words before the quotation.
  function signal(text, from, end) {
    const kind = s => /dissent/i.test(s) ? (/concur/i.test(s) ? 'part' : 'dissent') : /concur/i.test(s) ? 'concurrence' : /plurality/i.test(s) ? 'plurality' : null;
    const after = /^(?:[^()"“”]{0,40}\([^()]{0,120}\)){1,3}/.exec(text.slice(end, end + 300));
    const k = kind((after ? after[0] : '').replace(/[^()]*(\([^()]*\))/g, '$1'));
    if (k) return k;
    return kind(text.slice(Math.max(0, from - 160), from).split(/[.;]\s+(?=[A-Z“"])/).pop());
  }
  const SEPARATE = { dissent: 1, concurrence: 1, part: 1 };
  // the opinion a quotation was found in, in words, and what is wrong with how the brief labels it
  function partOf(r) {
    const by = (r.a || '').split(/,|\bdelivered\b|\bannounced\b|\bwith whom\b/)[0].replace(/^(?:mr\.?\s+)?(?:chief\s+)?justice\s+/i, '').replace(/[.\s]+$/, '').trim();
    const who = by && by.length < 30 && !/court|curiam/i.test(by) ? (by === by.toUpperCase() ? by.toLowerCase().replace(/(^|[\s-])[a-z]/g, m => m.toUpperCase()).replace(/\b(Mc|O['’])([a-z])/g, (m, a, b) => a + b.toUpperCase()) : by) : '';
    const own = /justice [^,]+,\s*(?:and )?justice /i.test(r.a || '') ? 'the joint ' : who ? `${who}’s ` : 'a ';
    return { majority: 'the opinion of the Court', percuriam: 'the per curiam opinion', plurality: 'the plurality opinion', dissent: own + 'dissent', concurrence: own + 'concurrence',
      part: who ? `${who}’s opinion concurring and dissenting in part` : 'an opinion concurring and dissenting in part' }[r.k] || '';
  }
  function mislabeled(r, sig) {
    if (r.status !== 'found' && r.status !== 'partial' || !r.k || r.k === 'other') return '';
    if (SEPARATE[r.k] && !SEPARATE[sig]) return `It comes from ${partOf(r)}, and the cite doesn’t say so.`;
    if (SEPARATE[sig] && !SEPARATE[r.k]) return `The brief calls it a ${sig === 'dissent' ? 'dissent' : 'separate opinion'}, but it was found in ${partOf(r)}.`;
    if (r.k !== 'part' && sig !== 'part' && SEPARATE[r.k] && r.k !== sig) return `The brief calls it a ${sig}, but it comes from ${partOf(r)}.`;
    return '';
  }
  // Quotations followed within 250 characters (before the next quotation) by a U.S. Reports cite.
  function quotesIn(text, I) {
    const S = volStarts(I), out = [];
    const qs = [...text.matchAll(QUOTE_RX)];
    qs.forEach((m, k) => {
      const endQ = m.index + m[0].length, stop = Math.min(endQ + 250, k + 1 < qs.length ? qs[k + 1].index : text.length);
      const c = AFTER_RX.exec(text.slice(endQ, stop));
      if (!c || !fragments(m[1]).length) return;
      const vol = +c[1];
      let e = null, pin = null;
      if (c[2]) { e = I.byCite.get(vol + ' U.S. ' + c[2]); pin = c[3] ? +c[3] : null; }
      else {
        pin = +c[4];
        let first = null; for (const p of S.get(vol) || []) { if (p <= pin) first = p; else break; }
        if (first != null) e = I.byCite.get(vol + ' U.S. ' + first);
      }
      if (e) out.push({ q: norm(m[1]), e, pin, cite: norm(c[0]), sig: signal(text, m.index, endQ + c.index + c[0].length) });
    });
    return out;
  }
  // Search the quotation's fragments, in order, in each opinion of the decision (sig: look in opinions of that kind first). d = OPINIONS[id] (ops[].p[] = [text, [[pos, page]]], ops[].fn).
  function matchQuote(d, q, sig) {
    const fr = fragments(q);
    if (!fr.length) return { status: 'skip' };
    const segs = [];   // one per paragraph: squashed text, its source map, markers, page at start, opinion
    let page = d.first != null ? String(d.first) : null;
    for (const [oi, o] of (d.ops || []).entries()) {
      for (const p of o.p || []) {
        const sq = squash(p[0] || '');
        segs.push({ sq, marks: p[1] || [], page0: page, oi, a: o.a, k: o.k });
        for (const mk of p[1] || []) page = String(mk[1]);
      }
      for (const f of o.fn || []) for (const p of f[1] || []) segs.push({ sq: squash(p[0] || ''), marks: [], page0: null, oi, a: o.a, k: o.k, note: f[0] });
    }
    const pageAt = (seg, i) => {
      const raw = seg.sq.map[i] ?? 0;
      let pg = seg.page0; for (const [pos, p] of seg.marks) if (pos <= raw) pg = String(p);
      return pg;
    };
    let best = null;
    const order = [...new Set(segs.map(s => s.oi))].map(oi => segs.filter(s => s.oi === oi));
    if (sig) order.sort((a, b) => (b[0].k === sig) - (a[0].k === sig));
    for (const mine of order) {
      let found = 0, first = null, lastSeg = 0, lastPos = 0;
      for (const f of fr) {
        let hit = null;
        for (let si = lastSeg; si < mine.length && !hit; si++) {
          const i = mine[si].sq.s.indexOf(f, si === lastSeg ? lastPos : 0);
          if (i >= 0) hit = { si, i };
        }
        if (!hit) continue;
        found++; lastSeg = hit.si; lastPos = hit.i + f.length;
        if (!first) { const s = mine[hit.si]; first = { page: pageAt(s, hit.i), note: s.note || null, oi: s.oi, a: s.a, k: s.k }; }
      }
      if (found === fr.length) return Object.assign({ status: 'found' }, first);
      if (found && (!best || found > best.found)) best = Object.assign({ status: 'partial', of: fr.length, found }, first);
    }
    return best || { status: 'missing' };
  }
  function opinionFile(id) {
    const ix = window.OPINION_INDEX || {};
    if ((ix.ids || []).includes(id)) return 'data/op/' + id.replace('/', '_') + '.js';
    if ((ix.r2 || []).includes(id) && ix.base) return ix.base + id.replace('/', '_') + '.js';
    return null;
  }

  /* ------------------------------------------------------------ 4) U.S. Code */
  const USC_RX = /\b(\d{1,2})\s+U\.\s?S\.\s?C\.?(?:\s+A\.)?\s*§§?\s*(\d{1,6}[a-z]?(?:-\d+[a-z]?)?)((?:\([a-zA-Z0-9]{1,4}\))*)/g;
  function uscCites(text) {
    const seen = new Map();
    for (const m of text.matchAll(USC_RX)) {
      const k = m[1] + '/' + m[2];
      const s = seen.get(k) || { title: m[1], sec: m[2], shown: norm(m[0]), n: 0 };
      s.n++; seen.set(k, s);
    }
    return [...seen.values()];
  }

  /* ------------------------------------------------------------ drawing */
  // el: container on the page; text: the pasted text; R: extract() result; I: case index; ctx: {loadScript, caseHref, alive()}
  function mount(el, text, R, I, ctx) {
    const P = pinIssues(text, I), Q = quotesIn(text, I), U = uscCites(text);
    const L = (R.lower || []).map(parseLower).filter(Boolean);
    el.innerHTML = `
      <div id="bc-pins"></div><div id="bc-quotes"></div><div id="bc-lower"></div><div id="bc-usc"></div>`;
    const q = s => el.querySelector(s);
    // pins
    if (P.checked) q('#bc-pins').innerHTML = `<h2 class="rc-h">Pin cites</h2>` + (P.issues.length
      ? `<p class="muted-line">${P.issues.length} of ${fmt(P.checked)} pin cites look wrong for the case they point to. Page ranges come from where each case begins in the U.S. Reports.</p>
         <ul class="mini-list rc-un bc-list">${P.issues.map(x => `<li class="bc-bad"><span class="t">${esc(x.cite)}</span><div class="m">${esc(x.why)} <a href="${ctx.caseHref(x.e[0])}">Open ${esc(x.e[1])}</a></div></li>`).join('')}</ul>`
      : `<p class="muted-line bc-ok">${P.checked > 1 ? `All ${fmt(P.checked)} pin cites fall within the pages of the case they cite.` : 'The one pin cite falls within the pages of the case it cites.'}</p>`);
    // U.S. Code
    if (U.length) q('#bc-usc').innerHTML = `<h2 class="rc-h">U.S. Code sections</h2><p class="muted-line">Linked to the code reader on this site. Check the version in force on the date that matters.</p>
      <ul class="mini-list rc-un bc-list">${U.map(u => `<li><a class="t" href="#/code/${esc(u.title)}/${esc(u.sec)}">${esc(u.title)} U.S.C. § ${esc(u.sec)}</a>${u.n > 1 ? ` <span class="m">×${u.n}</span>` : ''}</li>`).join('')}</ul>`;
    // quotations
    if (Q.length) {
      q('#bc-quotes').innerHTML = `<h2 class="rc-h">Quotations</h2><p class="muted-line">Checking ${Q.length} quotation${Q.length > 1 ? 's' : ''} against the opinion text…</p>`;
      const ids = [...new Set(Q.map(x => x.e[0]))];
      const loadIx = window.OPINION_INDEX ? Promise.resolve() : ctx.loadScript('data/op-index.js').catch(() => {});
      const check = () => loadIx.then(() => Promise.all(ids.map(id => {
        const f = opinionFile(id);
        if (!f || (window.OPINIONS || {})[id]) return null;
        return ctx.loadScript(f).catch(() => {});
      }))).then(() => {
        if (!ctx.alive()) return;
        const rows = Q.map(x => {
          const d = (window.OPINIONS || {})[x.e[0]];
          const r = d && d.ops && d.ops.length ? matchQuote(d, x.q, x.sig) : { status: opinionFile(x.e[0]) ? 'failed' : 'none' };
          r.label = mislabeled(r, x.sig);
          if ((r.status === 'found' || r.status === 'partial') && x.pin != null && r.page && +r.page !== x.pin && !r.note) r.pinOff = true;
          return { x, r };
        });
        const bad = rows.filter(({ r }) => r.status === 'missing' || r.status === 'partial' || r.pinOff || r.label).length, none = rows.filter(({ r }) => r.status === 'none').length, failed = rows.filter(({ r }) => r.status === 'failed').length;
        const say = ({ x, r }) => {
          const part = partOf(r), who = r.label ? ` <b class="bc-warn">${esc(r.label)}</b>` : '';
          if (r.status === 'found') return r.pinOff ? `<b class="bc-warn">Found on page ${esc(r.page)}, but cited at ${x.pin}.</b>${who}` : `Found${r.note ? ` in footnote ${esc(r.note)}` : r.page ? ` on page ${esc(r.page)}` : ''}${part && !r.label ? `, in ${esc(part)}` : ''}.${who}`;
          if (r.status === 'partial') return `<b class="bc-warn">Only ${r.found} of ${r.of} parts match the opinion text.</b> Check the wording between the ellipses or brackets.${r.page ? ` The first match is on page ${esc(r.page)}${part ? ` of ${esc(part)}` : ''}.` : ''}`;
          if (r.status === 'missing') return '<b class="bc-bad-t">Not found in the opinion text.</b> The wording may differ, or the quotation may come from another source.';
          return r.status === 'failed' ? '<b class="bc-warn">Not checked: the opinion didn’t load.</b>' : 'Not checked: this opinion’s text isn’t on the site.';
        };
        q('#bc-quotes').innerHTML = `<h2 class="rc-h">Quotations</h2>
          <p class="muted-line">${rows.length} quotation${rows.length > 1 ? 's' : ''} followed by a Supreme Court cite. ${bad ? `<b>${bad}</b> need a look.` : failed ? '' : 'No problems found.'}${none ? ` ${none} not checked: the opinion’s text isn’t on this site.` : ''}${failed ? ` <b>${failed}</b> not checked: the opinion didn’t load. <button type="button" class="btn btn-sm" data-retry>Try again</button>` : ''} Punctuation and capital letters are ignored; text in brackets and ellipses is skipped.</p>
          <ul class="mini-list rc-un bc-list">${rows.map(({ x, r }) => `<li class="${r.status === 'missing' || r.status === 'partial' || r.pinOff || r.label ? 'bc-bad' : ''}"><span class="t">“${esc(x.q.length > 160 ? x.q.slice(0, 157) + '…' : x.q)}”</span>
            <div class="m"><a href="${ctx.caseHref(x.e[0])}?tab=opinion">${esc(x.e[1])}</a>, ${esc(x.cite)}. ${say({ x, r })}</div></li>`).join('')}</ul>`;
        const again = q('[data-retry]');
        if (again) again.onclick = () => { again.disabled = true; check(); };
      });
      check();
    }
    // court of appeals cites
    if (L.length) {
      const keys = [...new Set(L.map(p => p.key).filter(Boolean))];
      q('#bc-lower').innerHTML = '';
      Promise.all(keys.map(k => (window.CIRCUIT_CITES || {})[k] ? null : ctx.loadScript('data/circuit-cites/' + k + '.js').catch(() => {}))).then(() => {
        const CC = window.CIRCUIT_CITES || {};
        const hits = L.map(p => ({ p, h: lookupLower(p, CC) }));
        const files = [...new Set(hits.filter(x => x.h).map(x => x.h.fy))].slice(0, 30);
        // a decision the site has no opinion for may still be one later courts describe (app-older.js), which gives its name, court and date
        const older = hits.filter(x => /^f(?:2d|3d|4th)$/.test(x.p.key || '') && !(x.h && x.h.exact)).slice(0, 80);
        return Promise.all([...files.map(fy => (window.CIRCUIT_IX || {})[fy] ? null : ctx.loadScript('data/circuit-index/' + fy + '.js').catch(() => {})),
          older.length ? window.LexCore.loadScriptOnce('app-older.js').then(() => Promise.all(older.map(async x => {
            const L = await window.LexOlder.at(`${x.p.vol}-F.${x.p.key.slice(1)}-${x.p.page}`).catch(() => []);
            const all = L.map((r, i) => ({ h: { fy: courtId(r[1]) + '-' + r[2].slice(0, 4), exact: true }, e: { n: r[0], d: r[2], href: window.LexOlder.href(`${x.p.vol}-F.${x.p.key.slice(1)}-${x.p.page}`, i) } }));
            const best = all.find(o => !compareLower(x.p, o.h, o.e).notes.length) || all[0];
            if (best) { x.h = best.h; x.e = best.e; }
          }))).catch(() => {}) : null]).then(() => hits);
      }).then(hits => {
        if (!ctx.alive() || !hits) return;
        const IX = window.CIRCUIT_IX || {};
        const rows = hits.map(({ p, h, e: found }) => {
          const e = found || h && (IX[h.fy] || [])[h.ei];
          return { p, h, e, c: e ? compareLower(p, h, e) : null };
        });
        const ok = rows.filter(r => r.e && !r.c.notes.length).length, warn = rows.filter(r => r.e && r.c.notes.length).length, out = rows.length - ok - warn;
        const old = document.getElementById('rc-lower'); if (old) old.remove();
        q('#bc-lower').innerHTML = `<h2 class="rc-h">Federal court of appeals cases</h2>
          <p class="muted-line">${ok} verified against court of appeals records${warn ? `, <b>${warn}</b> with something to check` : ''}${out ? `, ${out} not on this site (district courts, older or unpublished decisions): check those yourself` : ''}.</p>
          <ul class="mini-list rc-un bc-list">${rows.map(({ p, h, e, c }) => `<li class="${c && c.notes.length ? 'bc-bad' : ''}"><span class="t">${p.shown ? esc(p.shown) + ', ' : ''}${esc(p.cite)}</span>
            <div class="m">${e ? `<a href="${esc(e.href || `#/circuit/${c.court}/${c.year}/${e.i}`)}">${esc(e.n)}</a> · ${esc(COURT[c.court] || c.court)} · ${esc(e.d || c.year)}${c.notes.length ? '<br>' + c.notes.map(n => `<b class="bc-warn">${esc(n)}</b>`).join('<br>') : ' <span class="bc-ok">✓ citation matches</span>'}` : p.key ? 'Not among the court of appeals decisions on this site.' : 'Reporter not indexed here.'}</div></li>`).join('')}</ul>`;
      });
    }
  }

  window.LexBriefCheck = { mount, _test: { pinIssues, expandEnd, parseLower, lookupLower, compareLower, courtFrom, fragments, squash, quotesIn, matchQuote, uscCites, signal, partOf, mislabeled } };
})();
