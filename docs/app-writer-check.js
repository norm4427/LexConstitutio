/* The article writer's Check view (app-writer.js loads it): what to fix before the draft goes out.
   - Citations: articles without a first page (fill it in here), first pages that came from OpenAlex rather than the journal,
     journal names that look wrong, cases with neither a U.S. Reports cite nor a docket number, and pin cites that fall
     outside the pages of the case they cite (from where each case starts in its U.S. Reports volume, data/caseindex.js).
   - Quotations in the text: each one is looked for in the opinion of the case its footnote cites (the brief checker's
     matcher, app-briefcheck.js: punctuation and case ignored, ellipses and bracketed changes skipped) and the page it sits
     on is compared with the pin cite. Quotations from articles can't be checked here.
     Quotations from the Constitution are compared with its text; court of appeals opinions work like the Supreme Court's.
   - Cases the Court has overruled or repudiated since (data/overruled.js), and quotations with no footnote after them.
   - Footnotes with nothing in them.
   Every row goes to its footnote or its place in the text. Pure helpers are exported as LexWriterCheck._test. */
(function () {
  'use strict';
  if (window.LexWriterCheck) return;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  // "518", "518-19", "518–519" -> [518, 519]; anything else (slip op., "n.4") -> null
  function pinPages(pin) {
    const m = /^(\d{1,4})(?:\s*[-–]\s*(\d{1,4}))?(?:\s*(?:&|,|n\.).*)?$/.exec(String(pin || '').trim());
    if (!m) return null;
    const a = +m[1];
    if (!m[2]) return [a, a];
    let b = +m[2];
    if (b < a) { const p = 10 ** m[2].length; b = a - (a % p) + b; if (b < a) b += p; }
    return [a, b];
  }
  // where each case starts in its U.S. Reports volume: vol -> sorted first pages
  function volumes(CI) {
    const m = new Map();
    for (const r of (CI && CI.n) || []) {
      const c = /^(\d+) U\.S\. (\d+)$/.exec(r[2] || '');
      if (!c) continue;
      if (!m.has(c[1])) m.set(c[1], []);
      m.get(c[1]).push(+c[2]);
    }
    for (const l of m.values()) l.sort((a, b) => a - b);
    return m;
  }
  // a pin is wrong when it falls before the case's first page or at or past the page where the next case begins
  function pinOutside(cite, pin, V) {
    const c = /^(\d+) U\.S\. (\d+)$/.exec(cite || ''), p = pinPages(pin);
    if (!c || !p) return '';
    const first = +c[2], next = (V.get(c[1]) || []).find(x => x > first);
    if (p[0] < first) return `Page ${p[0]} is before the case begins (page ${first}).`;
    if (next && p[1] > next) return `Page ${p[1]} is past where the case ends (the next case in volume ${c[1]} begins at ${next}).`;
    return '';
  }
  // quotations in the text: the last “…” closed right before a footnote marker in the same paragraph
  function quotesBefore(textBefore) {
    const m = /“([^“”]{8,2000})”[\s.,;:!?]{0,3}$/.exec(textBefore.replace(/\u200B/g, ''));
    return m ? m[1] : '';
  }

  // quotations of eight words or more in a paragraph with no footnote anywhere after them; parts: [{t} or {fn: 1}] in order
  function unfooted(parts) {
    let text = '', last = -1;
    for (const p of parts) { if (p.fn) last = text.length; else text += p.t.replace(/\u200B/g, ''); }
    return [...text.matchAll(/“([^“”]{30,2000})”/g)].filter(m => m.index > last || last < 0).filter(m => m[1].trim().split(/\s+/).length >= 8).map(m => m[1]);
  }
  // case id -> {k: what the site's overruled list says, by: [[later case, year]]}
  function badLaw(O) {
    const m = new Map();
    for (const p of (O && O.pairs) || []) {
      const v = m.get(p.o[0]) || { k: p.p ? 'Overruled in part' : 'Overruled', by: [] };
      if (!p.p) v.k = 'Overruled';
      v.by.push([p.g[1], p.g[3]]); m.set(p.o[0], v);
    }
    for (const r of (O && O.rep) || []) if (!m.has(r.c[0])) m.set(r.c[0], { k: r.k || 'Repudiated', by: (r.by || []).map(b => [b[1], b[3]]) });
    return m;
  }

  function mount(L) {
    const el = document.createElement('div');
    el.className = 'wr-check';
    L.addView('check', 'Check', el);
    L.onShow.check = () => run(L, el);
  }
  async function run(L, el) {
    el.innerHTML = '<div class="wr-ck"><p class="wr-muted">Checking the citations and quotations…</p></div>';
    L.drawCites();
    const st = L.st, cites = L.citeOrder(), order = L.order();
    const [CI, , OV] = await Promise.all([L.caseIndex().catch(() => null), window.LexBriefCheck ? null : window.LexCore.loadScriptOnce('app-briefcheck.js').catch(() => null), window.LexCore.loadData('overruled', 'OVERRULED').catch(() => null)]);
    const bad0 = badLaw(OV), S = window.LexWriterSources, seenLaw = new Set();
    const V = volumes(CI);
    const rows = { cite: [], quote: [], bare: [], note: [] };
    const fnOf = n => order[n - 1];
    // citations
    const seenFp = new Set();
    for (const c of cites) {
      const x = st.src[c.s]; if (!x) continue;
      const at = { fn: c.fn, fid: fnOf(c.fn) };
      if (x.k === 'a' && !x.fp && !seenFp.has(c.s)) { seenFp.add(c.s); rows.cite.push(Object.assign({ bad: true, fpIn: c.s, t: `No first page for ${x.t}.`, m: 'Bluebook cites need it. Add it from the article’s first page (the PDF, or the journal’s table of contents).' }, at)); }
      if (x.k === 'a' && x.fpFrom && !seenFp.has(c.s)) { seenFp.add(c.s); rows.cite.push(Object.assign({ fpIn: c.s, t: `First page ${x.fp} for ${x.t} comes from OpenAlex.`, m: 'The journal’s own record had none. Confirm it against the article, or change it here.' }, at)); }
      if (x.k === 'a' && x.jwarn) rows.cite.push(Object.assign({ bad: true, t: `The journal name for ${x.t} looks wrong: “${x.jn}”.`, m: 'The site’s record names a repository or another publication. Check the article and type the journal into the footnote instead.' }, at));
      if (x.k === 'c' && !x.cite && !x.docket) rows.cite.push(Object.assign({ bad: true, t: `${x.name} has no reporter cite or docket number here.`, m: 'Open the case page to find one.' }, at));
      const law = x.k === 'c' && !x.ct && bad0.get(x.id);
      if (law && !seenLaw.has(c.s)) {   // fine when the draft says so in one of the footnotes that cite it
        seenLaw.add(c.s);
        const said = cites.some(d => d.s === c.s && /overrul|abrogat|supersed|repudiat/i.test((d.paren || '') + ' ' + ((L.noteText(fnOf(d.fn)) || {}).textContent || '')));
        if (!said) rows.cite.push(Object.assign({ bad: true, t: `${x.name}, ${x.cite || x.year}: ${law.k[0].toLowerCase() + law.k.slice(1)}${law.by.length ? ' by ' + law.by.map(b => `${b[0]} (${b[1]})`).join(' and ') : ''}.`, m: 'If you cite it for what it once held, say so in the footnote with a parenthetical or an “overruled by” cite.' }, at));
      }
      if (x.k === 'b' && !x.y) rows.cite.push(Object.assign({ bad: true, t: `${x.t} has no year.`, m: 'Click the citation in its footnote and add the edition and year.' }, at));
      if (x.k === 'b' && x.lib && !x.ed) rows.cite.push(Object.assign({ t: `${x.t} is cited by the year it first appeared (${x.y}).`, m: 'If you used a later edition, add its editor and year to the citation.' }, at));
      if (x.k === 'c' && x.cite) { const why = pinOutside(x.cite, c.pin, V); if (why) rows.cite.push(Object.assign({ bad: true, t: `${x.name}, ${x.cite}, at ${c.pin}`, m: why }, at)); }
    }
    const lower = new Map(cites.map(c => [c.s, c]).filter(([k]) => st.src[k] && st.src[k].k === 'c' && st.src[k].ct).reverse());      // each with its first footnote
    await Promise.all([...lower].map(async ([k, c]) => {
      const x = st.src[k], t = await S.treatment(x);
      if (!t || cites.some(d => d.s === k && /overrul|abrogat|supersed|revers|vacat|disapprov/i.test((d.paren || '') + ' ' + ((L.noteText(fnOf(d.fn)) || {}).textContent || '')))) return;
      rows.cite.push({ bad: true, t: `${x.name}, ${x.cite || x.year}: ${t[0].toLowerCase() + t.slice(1)}, according to a later decision.`, m: 'Open the case to read what the later decision says, and add that history to the footnote if you still cite it.', fn: c.fn, fid: fnOf(c.fn) });
    }));
    // quotations
    const work = [];
    L.ed.querySelectorAll('sup.fn').forEach(sup => {
      const block = sup.closest('p,li,blockquote,h2,h3') || L.ed, r = document.createRange();
      r.setStart(block, 0); r.setEndBefore(sup);
      const q = quotesBefore(r.toString()); if (!q) return;
      const n = order.indexOf(sup.dataset.id) + 1, c = cites.find(x => x.fn === n), x = c && st.src[c.s];
      work.push({ q, n, fid: sup.dataset.id, c, x });
    });
    const ops = new Map();
    await Promise.all([...new Set(work.filter(w => w.x && w.x.k === 'c').map(w => w.x))].map(async x => ops.set(x.id, await L.opinion(x.id, x))));
    const provisions = new Map();
    for (const w of work) if (w.x && /^[usr]$/.test(w.x.k) && !provisions.has(w.x.id)) provisions.set(w.x.id, await S.textOf(w.x).then(t => t.length > 1 ? [...t, t.join(' ')] : t).catch(() => []));      // whole as well, for a quotation that runs over two subsections
    for (const w of work) {
      const at = { fn: w.n, fid: w.fid, marker: true }, short = w.q.length > 140 ? w.q.slice(0, 137) + '…' : w.q;
      if (!w.c) { rows.quote.push(Object.assign({ bad: true, t: `“${short}”`, m: 'Its footnote cites no source yet.' }, at)); continue; }
      if (/^[usr]$/.test(w.x.k) && window.LexBriefCheck && provisions.get(w.x.id).length) {
        const r = LexBriefCheck._test.matchQuote({ ops: [{ p: (provisions.get(w.x.id) || []).map(t => [t]) }] }, w.q);
        const name = S.title(w.x);
        rows.quote.push(Object.assign(r.status === 'found' ? { t: `“${short}”`, m: `Matches the text of ${name}.` }
          : r.status === 'skip' ? { t: `“${short}”`, m: `Too short to check against ${name}.` } : { bad: true, t: `“${short}”`, m: `These words aren’t all in ${name}. Check the wording and the ${w.x.k === 'u' ? 'clause' : 'section'}.` }, at));
        continue;
      }
      if (/^[srbwo]$/.test(w.x.k)) { rows.quote.push(Object.assign({ t: `“${short}”`, m: `From ${S.title(w.x)}: check this one by hand.` }, at)); continue; }
      if (w.x.k !== 'c') { rows.quote.push(Object.assign({ t: `“${short}”`, m: `From ${w.x.t}: articles can’t be checked here. Compare it with the PDF.` }, at)); continue; }
      const d = ops.get(w.x.id);
      if (!d || !window.LexBriefCheck) { rows.quote.push(Object.assign({ t: `“${short}”`, m: `The opinion text for ${w.x.name} isn’t on this site, so check it by hand.` }, at)); continue; }
      const r = LexBriefCheck._test.matchQuote(d, w.q), pin = pinPages(w.c.pin);
      const who = r.k && r.k !== 'majority' ? ` (in ${r.a ? r.a.replace(/[,.]+$/, '') + '’s ' : 'a '}${r.k === 'dissent' ? 'dissent' : r.k === 'concurrence' ? 'concurrence' : 'separate opinion'})` : '';
      const pg = w.x.pd ? 'paragraph' : 'page', on = w.x.pd ? ' in paragraph' : ' on page';
      if (r.status === 'found') {
        const off = pin && r.page && !r.note && (+r.page < pin[0] || +r.page > pin[1]);
        if (!w.c.pin) rows.quote.push(Object.assign({ bad: true, t: `“${short}”`, m: `Found in ${w.x.name}${r.page ? `${on} ${r.page}` : ''}${who}, but the citation has no pin ${pg}.` }, at));
        else rows.quote.push(Object.assign({ bad: !!off, t: `“${short}”`, m: off ? `Found ${on.trim()} ${r.page}${who}, but cited at ${w.c.pin}.` : `Found in ${w.x.name}${r.note ? ' in footnote ' + r.note : r.page ? `${on} ${r.page}` : ''}${who}.` }, at));
      } else if (r.status === 'partial') rows.quote.push(Object.assign({ bad: true, t: `“${short}”`, m: `Only ${r.found} of ${r.of} parts match the opinion text. Check the words between the ellipses or brackets.${r.page ? ` The first match is ${on.trim()} ${r.page}.` : ''}` }, at));
      else if (r.status === 'missing') rows.quote.push(Object.assign({ bad: true, t: `“${short}”`, m: `Not found in the opinion text of ${w.x.name}. The wording may differ, or it may come from another source.` }, at));
    }
    // quotations nothing is cited for
    L.ed.querySelectorAll('p,li,blockquote').forEach(b => {
      if (b.querySelector('p,li')) return;
      const parts = [];
      (function walk(n) { for (const c of n.childNodes) { if (c.nodeType === 3) parts.push({ t: c.data }); else if (c.nodeType === 1) { if (c.matches('sup.fn')) parts.push({ fn: 1 }); else walk(c); } } })(b);
      for (const q of unfooted(parts)) rows.bare.push({ bad: true, el: b, t: `“${q.length > 140 ? q.slice(0, 137) + '…' : q}”`, m: 'No footnote follows this quotation in its paragraph.' });
    });
    // notes to yourself, [[like this]]
    if (window.LexWriterTools) for (const t of LexWriterTools.selfNotes(L.ed.textContent + ' ' + L.notesEl.textContent)) rows.note.push({ bad: true, plain: true, t: `[[${t}]]`, m: 'A note to yourself. Take it out before the draft goes out.' });
    // empty footnotes
    order.forEach((fid, k) => { const b = L.noteText(fid); if (b && !b.textContent.replace(/[\s\u200B]/g, '')) rows.note.push({ bad: true, fn: k + 1, fid, t: `Footnote ${k + 1} is empty.`, m: 'Type it, or delete its marker in the text.' }); });
    const bad = [...rows.cite, ...rows.quote, ...rows.bare, ...rows.note].filter(r => r.bad).length;
    for (const l of Object.values(rows)) for (const r of l) r.m = r.m.replace(/([^.])\.\.(?=\s|$)/g, '$1.');   // a name that ends in "Inc." at the end of a sentence
    const list = (h, xs, none) => `<section><h2>${h}</h2>${xs.length ? `<ul class="wr-ck-list">${xs.map((r, i) => `<li class="${r.bad ? 'bad' : ''}"><div class="t">${esc(r.t)}</div><div class="m">${esc(r.m)}</div>
        <div class="a">${r.fpIn ? `<label>First page <input inputmode="numeric" data-fp="${esc(r.fpIn)}" value="${esc(st.src[r.fpIn].fp || '')}" aria-label="First page"></label>` : ''}${r.plain ? '' : r.el ? `<button type="button" class="btn btn-ghost btn-sm" data-bare="${rows.bare.indexOf(r)}">Go to the quotation</button>` : `<button type="button" class="btn btn-ghost btn-sm" data-go="${esc(r.fid)}" data-mk="${r.marker ? 1 : ''}">${r.marker ? 'Go to the quotation' : 'Go to footnote ' + r.fn}</button>`}</div></li>`).join('')}</ul>` : `<p class="wr-muted">${none}</p>`}</section>`;
    el.innerHTML = `<div class="wr-ck">
      <p class="wr-ck-sum ${bad ? 'bad' : 'ok'}">${bad ? `${bad} thing${bad === 1 ? '' : 's'} to fix before the draft goes out.` : 'Nothing to fix: every citation is complete and every quotation that could be checked matches.'}</p>
      ${list('Citations', rows.cite, `All ${cites.length} citation${cites.length === 1 ? ' is' : 's are'} complete, and every case pin falls within its case.`)}
      ${list('Quotations', rows.quote, 'No quotations in the text are followed by a footnote.')}
      ${rows.bare.length ? list('Quotations with no footnote', rows.bare, '') : ''}
      ${rows.note.length ? list('Loose ends', rows.note, '') : ''}
      <p class="wr-muted">The forms themselves (Id., supra, short case names, signals) are set as you write and follow Bluebook rules 4.1, 10.9, 12.10, 15.10 and 16.9. Quotations are matched to the site’s opinion text with punctuation and capital letters ignored.</p></div>`;
    el.querySelectorAll('[data-go]').forEach(b => b.onclick = () => b.dataset.mk ? L.goMarker(b.dataset.go) : L.goNote(b.dataset.go));
    el.querySelectorAll('[data-bare]').forEach(b => b.onclick = () => { const t = rows.bare[+b.dataset.bare].el; L.show('write'); t.scrollIntoView({ block: 'center', behavior: 'smooth' }); });
    el.querySelectorAll('[data-fp]').forEach(i => i.onchange = () => {
      const x = st.src[i.dataset.fp], v = i.value.trim();
      if (!/^\d{1,5}$/.test(v)) { i.value = x.fp || ''; return; }
      x.fp = +v; delete x.fpFrom; L.drawCites(); L.schedule(); L.toast('First page saved for this draft.');
      run(L, el);
    });
  }
  window.LexWriterCheck = { _test: { pinPages, volumes, pinOutside, quotesBefore, unfooted, badLaw } };
  if (window.LexWriter) window.LexWriter.extend(mount);
})();
