/* The Opinion tab on case pages: the Court's opinions as integrated text (data/op/<id>.js, built by scripts/build_opinions.py;
   format in PLANS/opinion-reader.md). Opinion of the Court, concurrences and dissents with their authors; *page markers (tap
   one to copy a pin cite; ctx.citeFor(pin, reporterCite) gives the Bluebook form, app-bluebook.js); footnotes in a popover on tap; cited cases, statutes, Constitution clauses and law review
   articles as links with a hover/tap card; a table of authorities. Text size is remembered in localStorage (cl-op-size).
   app.js calls LC_OPINION.show(panel, case, ctx) when the tab opens. */
(function () {
  const KIND = { majority: 'Opinion of the Court', plurality: 'Plurality opinion', concurrence: 'Concurring opinion', dissent: 'Dissenting opinion',
    part: 'Concurring in part, dissenting in part', percuriam: 'Per curiam', other: 'Opinion',
    ruling: 'Order of the Court', statement: 'Statement', chambers: 'Opinion in chambers' };   // the last three: app-rulings.js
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
    a = a.split(/,? with whom|,? joined by| (?:delivered|announced) |, dissenting|, concurring/i)[0].replace(/[,.:;\s]+$/, '');
    return a.length > 70 ? a.slice(0, 67) + '…' : a;
  }

  // what the report prints after the opinions, which no Justice signed (LABELS in scripts/court_text.py): its name stands alone
  const LABEL = /^(?:Order of the Court|Final order of the Court|Order of reference|Reporter’s note|Arguments of counsel|Appendix)$/;
  const kindOf = o => LABEL.test(o.a || '') ? o.a : KIND[o.k] || 'Opinion';
  const byline = o => LABEL.test(o.a || '') ? '' : o.who || shortAuthor(o.a);   // who: the justice's name put right (data/op-who, build_opinion_authors.py)

  async function opinionData(id, ctx) {
    const ix = window.OPINION_INDEX || {};
    // Circuit opinions pass their own R2 path. Reuse the same loader for verification and reading.
    const file = ctx.file || ((ix.ids || []).includes(id) || !ix.base ? 'data/op/' : ix.base) + id.replace('/', '_');
    if (!(window.OPINIONS || {})[id]) await ctx.loadScriptOnce(file + '.js');
    const d = (window.OPINIONS || {})[id];
    if (!d || !d.ops.length) throw new Error('The opinion text is not available');
    return d;
  }

  const trim = x => (x || '').replace(/[,.:;\s]+$/, '');
  const lead = (o, pi) => o.a && ((pi === 0 && trim(o.p[0][0]) === trim(o.a)) || (pi === 1 && trim(o.p[0][0]) === trim(o.a) && o.p[1][0].length < 140 && /^(delivered|announced|dissenting|concurring|filed|in which|with whom|per curiam)/i.test(o.p[1][0])));
  const spaces = s => s.replace(/\s+/g, ' ').trim();
  // Identity is scoped to the case. Neither the order of opinions nor paragraph numbers are permanent.
  const opinionId = o => String(o.id ?? [o.k, spaces(o.a || '')].filter(Boolean).join('-'));
  const word = ch => !!ch && /[\p{L}\p{N}]/u.test(ch);

  // Only whitespace may differ. Keep original UTF-16 offsets for the reader's annotations.
  function passage(d, text) {
    const quote = spaces(text);
    if (!quote || quote.length > 2000) return { error: 'Invalid passage link.' };
    const ambiguous = { error: 'Multiple matches in the opinion text.' };
    let hit, page, nextPage, noteHit = false;
    for (const [oi, o] of d.ops.entries()) {
      const rows = [], parts = [];
      let offset = 0;
      for (const [pi, p] of o.p.entries()) {
        const s = lead(o, pi) ? '' : spaces(p[0]);
        rows.push({ p, offset, length: s.length });
        if (s) { parts.push(s); offset += s.length + 1; }
      }
      const body = parts.join(' ');
      let start = -1;
      for (let i = body.indexOf(quote); i >= 0; i = body.indexOf(quote, i + 1)) {
        if ((word(quote[0]) && word(body[i - 1])) || (word(quote.at(-1)) && word(body[i + quote.length]))) continue;
        if (hit || start >= 0) return ambiguous;
        start = i;
      }
      // A footnote is separate from the body. Never join it into a sentence or silently pick a duplicate.
      if (o.fn.some(f => spaces(f[1].map(p => p[0]).join(' ')).includes(quote))) noteHit = true;
      const ranges = new Map();
      for (const { p, offset, length } of rows) {
        const a = Math.max(0, start - offset), b = Math.min(length, start + quote.length - offset);
        let range;
        if (start >= 0 && a < b) {
          const ix = [];
          for (const m of p[0].matchAll(/\s+|\S/g)) if (ix.length || /\S/.test(m[0])) ix.push(m.index);
          range = [ix[a], ix[b] ?? p[0].length];
          ranges.set(p, range);
        }
        for (const [pos, pg] of p[1]) {
          if (hit || (range && pos > range[0])) {
            if (!nextPage) nextPage = String(pg);
          } else page = { oi, pg: String(pg), atStart: range && pos === range[0] };
        }
        if (range && !hit) hit = { quote, oi, oid: opinionId(o), page, ranges };
      }
    }
    if (!hit) return { error: 'No exact match in the opinion body.' };
    if (noteHit || d.ops.filter(o => opinionId(o) === hit.oid).length !== 1) return ambiguous;
    // Some scans skip page markers (e.g. Miranda jumps from 442 to 445). Do not guess a pin.
    if (page && !page.atStart && Number(nextPage) !== Number(page.pg) + 1) hit.page = null;
    return hit;
  }

  function passageHref(path, hit) {
    return path + '?' + new URLSearchParams({ tab: 'opinion', op: hit.oi, oid: hit.oid, quote: hit.quote });
  }

  function Reader(panel, c, d, ctx) {
    if (ctx.cases && window.lcMainCites) lcMainCites(d, ctx.cases, ctx.caseById);
    const caseOf = id => ctx.caseById(id);
    const artById = (() => { let m = null; return id => { if (!m) m = new Map((ctx.articles || []).map(a => [a.id, a])); return m.get(id); }; })();
    const hashFor = ctx.hashFor;
    const year = x => (x && ((x.dec || '').slice(0, 4) || x.y || x.t)) || '';
    const statutes = () => (window.STATUTE_REFS && window.STATUTE_REFS.statutes) || [];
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

    const hp = new URLSearchParams(window.lcRoute().split('?')[1] || '');
    const target = hp.has('quote') ? passage(d, hp.get('quote')) : null;
    const problem = target && (target.error || (target.oid !== hp.get('oid') && 'The linked opinion could not be verified.'));
    const match = !problem && target;
    const star = m => `<span class="op-pg" data-pg="${esc(m[1])}" role="button" tabindex="0" title="Page ${esc(m[1])}. Tap to copy a pin cite">[*${esc(m[1])}]</span>`;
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
      const range = match && match.ranges.get(p);
      if (range) range.forEach(x => pts.add(x));
      ital.forEach(([a, b]) => { pts.add(a); pts.add(b); });
      cs.forEach(x => { pts.add(x.s); pts.add(x.e); });
      stars.forEach(x => pts.add(x[0]));
      (withNotes ? notes : []).forEach(x => pts.add(x[0]));
      const xs = [...pts].filter(v => v >= 0 && v <= t.length).sort((a, b) => a - b);
      let out = '';
      for (let i = 0; i < xs.length; i++) {
        const x = xs[i], y = xs[i + 1];
        stars.forEach(m => { if (m[0] === x) out += star(m); });
        if (withNotes) notes.forEach(m => { if (m[0] === x) out += `<sup class="op-fn" data-o="${oi}" data-f="${m[1]}" role="button" tabindex="0">${esc(d.ops[oi].fn[m[1]][0])}</sup>`; });
        if (y === undefined) break;
        let seg = esc(t.slice(x, y));
        if (range && range[0] <= x && y <= range[1]) seg = `<mark class="op-passage">${seg}</mark>`;
        if (ital.some(([a, b]) => a <= x && y <= b)) seg = `<i>${seg}</i>`;
        const ct = cs.find(q => q.s <= x && y <= q.e);
        if (ct && ct.s === x) out += `<a class="op-cite op-${ct.t}" href="${esc(href(ct.t, ct.g))}" data-t="${ct.t}" data-g="${esc(ct.g)}">`;
        out += seg;
        if (ct && ct.e === y) out += '</a>';
      }
      return out;
    }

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
    const opHref = i => ctx.base ? ctx.base + (i ? '?op=' + i : '') : `#/case/${c.id}?tab=opinion${i ? '&op=' + i : ''}`;
    let cur = match ? match.oi : Number(hp.get('op'));
    if (!Number.isInteger(cur) || cur < 0 || cur >= d.ops.length) cur = 0;
    panel.innerHTML = `<div class="op-reader" style="--op-size:${SIZES[sz]}px">
      ${problem ? `<p class="muted-line" role="status">${esc(problem)} No passage highlighted.</p>` : ''}
      <div class="op-bar">
        <div class="op-toc" role="navigation" aria-label="Opinions">${d.ops.map((o, i) => `<a href="${opHref(i)}" data-scroll-top class="${i === cur ? 'on' : ''}"${i === cur ? ' aria-current="page"' : ''}>${esc(kindOf(o))}${byline(o) && (i || o.k !== 'majority') ? ` <span>${esc(byline(o))}</span>` : ''}</a>`).join('')}</div>
        <div class="op-tools">${ctx.toaHref ? `<a class="op-toa-link" href="${esc(ctx.toaHref)}">Table of authorities</a>` : `<button type="button" data-act="toa" aria-expanded="false">Table of authorities (${count})</button>`}
          <span class="op-size"><button type="button" data-act="dn" aria-label="Smaller text">A−</button><button type="button" data-act="up" aria-label="Larger text">A+</button></span>${window.LexFocus ? LexFocus.button() : ''}</div>
      </div>
      <div class="op-toa" hidden>${toaHtml() || '<p class="muted-line">No linked authorities.</p>'}</div>
      <div class="op-text">${d.ops.map((o, oi) => `<section class="op-sec" id="op${oi}"${oi === cur ? '' : ' hidden'}>
        <h3>${o.p.slice(0, 2).flatMap((p, i) => lead(o, i) ? p[1].map(star) : []).join('')}${esc(kindOf(o))}${byline(o) ? `<span>${esc(byline(o))}</span>` : ''}</h3>
        ${o.p.map((p, pi) => lead(o, pi) ? '' : `<p id="op${oi}-p${pi}"${p[5] ? ' class="op-bq"' : ''}>${paraHtml(p, oi, true)}</p>`).join('')}
        ${o.fn.length ? `<details class="op-notes"><summary>Footnotes (${o.fn.length})</summary>${o.fn.map((f, fi) => `<div class="op-note" id="op${oi}-n${fi}"><b>${esc(f[0])}</b> ${f[1].map(q => `<span>${paraHtml(q, oi, false)}</span>`).join(' ')}</div>`).join('')}</details>` : ''}
      </section>`).join('')}</div>
      <p class="op-src">Text: ${esc(d.src)}${/Caselaw Access Project/.test(d.src || '') ? ' (read by OCR from the printed volume and corrected, so scanning errors are possible)' : /supremecourt\.gov/.test(d.src || '') ? ' (taken from the Court’s own PDF, not OCR)' : ''}. [*N] marks the start of page N of ${esc(d.cite.replace(/ \d+$/, ''))}; tap it to copy a pin cite or a link to that page. Select any passage to copy it as a quotation with its citation, or to copy a pin cite. Links to cases, statutes, constitutional clauses and law review articles are matched automatically by citation. Check quotations against the official report.</p>
    </div>`;
    const root = panel.querySelector('.op-reader');
    linkMoreAuthorities(root, ctx);
    // state court citations -> the state decisions on this site
    if (ctx.loadScriptOnce && window.LexCore && LexCore.bulkUrl) ctx.loadScriptOnce('app-state-cites.js').then(() => LexStateCites.link(root.querySelector('.op-text'), String(c.id || '').startsWith('s/') && ctx.file ? ctx.file.split('/state/op/')[1] : '')).catch(() => {});
    // the pages and passages later decisions cite most (data/key-passages, build_key_passages.py)
    const dec = Math.floor((parseInt(String(c.y || '').slice(0, 4), 10) || 0) / 10) * 10;
    if (dec && ctx.loadScriptOnce && /^(\d{4}(-\d{4})?|scdb)\//.test(c.id || '')) ctx.loadScriptOnce(`data/key-passages/${dec}.js`).catch(() => {}).then(() => {
      const k = (window.KEY_PASSAGES || {})[c.id];
      if (!k || !root.isConnected) return;
      // the most-cited pages and passages box (app-flags.js) sits just above the text, closed so the opinion starts near the top
      if (window.LexFlags && LexFlags.keyPassagesEl && !document.getElementById('case-keyp')) root.insertBefore(LexFlags.keyPassagesEl(c, k), root.querySelector('.rev-wrap') || root.querySelector('.op-text'));
    });
    pageCites(root, c);
    // Keep the opinion and author visible below the site's sticky header after a passage jump.
    const headerHeight = document.querySelector('.topbar')?.offsetHeight || 0;
    root.style.setProperty('--op-header', headerHeight + 'px');
    if (window.LexFocus) {
      const op = d.ops[cur] || {}, back = window.lcRoute();
      LexFocus.attach(root.querySelector('.lf-btn'), { target: root, doc: 'case:' + c.id, chLabel: c.n || d.cite, title: c.n || d.cite,
        cite: [c.n, d.cite].filter(Boolean).join(', ') + (op.a ? ` (${byline(op)})` : ''), href: () => back });
    }

    // ------------- page links (?pg=N in the hash) and quoting with a citation
    const baseCite = ctx.cite || d.cite || '';
    const paren = ctx.paren || (year(c) ? `(${year(c)})` : '');
    const isReporter = /^\d+ [A-Za-z].* \d+$/.test(baseCite);   // "163 U.S. 537", not a docket number such as "25-1162"
    const copyText = s => (navigator.clipboard ? navigator.clipboard.writeText(s) : Promise.reject()).then(() => true, () => false);
    const copyRich = x => window.LexCite ? LexCite.copy(x) : copyText(x.text);
    function linkWith(key, val) {
      const [h, q] = window.lcRoute().split('?'), p = new URLSearchParams(q || '');
      p.set('tab', 'opinion'); if (cur) p.set('op', cur); else p.delete('op');
      for (const k of ['pg', 'para', 'fn', 'fp', 'oid', 'quote']) p.delete(k);
      p.set(key, val);
      return location.origin + location.pathname + h + '?' + p.toString();
    }
    const pageHref = pg => linkWith('pg', pg);
    const flash = el => { el.scrollIntoView({ block: 'center' }); el.classList.add('op-flash'); setTimeout(() => el.classList.remove('op-flash'), 2500); };
    // Same-case navigation restores the previous scroll at 120 ms. Explicit passage/page links take priority.
    const afterRoute = fn => setTimeout(() => { if (root.isConnected && !panel.hidden) fn(); }, 160);
    const wantPg = !target && hp.get('pg'), wantPara = !target && hp.get('para');
    if (target) afterRoute(() => {
      const el = root.querySelector(problem ? '[role="status"]' : '.op-passage');
      if (!el) return;
      const bar = root.querySelector('.op-bar');
      const top = headerHeight + 16 + (getComputedStyle(bar).position === 'sticky' ? bar.offsetHeight : 0);
      window.scrollBy(0, el.getBoundingClientRect().top - Math.max(top, innerHeight * 0.35));
    });
    // Footnote and paragraph within the note, both zero-based in the source.
    if (!target && !wantPg && !wantPara && /^\d+$/.test(hp.get('fn'))) afterRoute(() => {
      const note = root.querySelector('#op' + cur + '-n' + hp.get('fn'));
      if (!note) return;
      note.closest('details').open = true;
      flash(note.querySelectorAll(':scope > span')[Number(hp.get('fp'))] || note);
    });
    // ?para=N: paragraph N of the opinion shown (numbered from 0 in the source file, so links stay stable)
    if (wantPara && /^\d+$/.test(wantPara)) afterRoute(() => { const el = root.querySelector(`#op${cur}-p${wantPara}`); if (el) flash(el); });
    if (wantPg) afterRoute(() => {
      const find = sec => sec && [...sec.querySelectorAll('.op-pg')].find(x => x.dataset.pg === wantPg && !x.closest('.op-notes'));
      let m = find(root.querySelector('#op' + cur));
      if (!m) {   // the page starts in another opinion (a concurrence or dissent): open that one
        const other = [...root.querySelectorAll('.op-sec')].find(s => find(s));
        if (other) { const p = new URLSearchParams(window.lcRoute().split('?')[1] || ''); p.set('op', other.id.slice(2)); location.replace(window.lcRoute().split('?')[0] + '?' + p.toString()); }
        return;
      }
      m.classList.add('op-pg-on');
      flash(m);
    });
    // Bluebook page ranges keep the last two digits: 177-78, 1177-80
    const pinRange = (a, b) => {
      if (!b || a === b) return a;
      if (a.length === b.length && a.length > 2 && a.slice(0, -2) === b.slice(0, -2)) return `${a}-${b.slice(-2)}`;
      return `${a}-${b}`;
    };
    let qbtn = null, selTimer = null;
    function selectedText(range) {
      const fragment = range.cloneContents();
      fragment.querySelectorAll('.op-pg, .op-pgcit, .op-fn').forEach(el => el.remove());
      fragment.querySelectorAll('p').forEach(el => el.after(' '));
      return spaces(fragment.textContent);
    }
    function pinFor(range) {
      const marks = [...root.querySelectorAll('.op-text .op-pg')].filter(x => !x.closest('.op-notes'));
      let start = '', end = '', next = '', gap = false;
      for (const m of marks) {
        const pos = range.comparePoint(m, 0);
        if (pos < 0) start = m.dataset.pg;
        else if (pos === 0) {
          if (+m.dataset.pg !== +(end || start) + 1) gap = true;
          end = m.dataset.pg;
        }
        else { next = m.dataset.pg; break; }
      }
      return isReporter && start && !gap && +next === +(end || start) + 1 ? pinRange(start, end) : '';
    }
    // Bluebook form from app-bluebook.js when the page passes citeFor; otherwise the plain "Name, cite, pin (paren)"
    function citeWith(pin) {
      const b = ctx.citeFor && ctx.citeFor(pin, d.cite);
      if (b) return b;
      const t = [c.n, isReporter ? baseCite : baseCite ? 'No. ' + baseCite : '', pin].filter(Boolean).join(', ') + (paren ? ' ' + paren : '');
      return { text: t, html: esc(t) };
    }
    function quoteFor(range) {
      const text = selectedText(range), cite = citeWith(pinFor(range));
      return { text, cite: `“${text}” ${cite.text}.`, html: `“${esc(text)}” ${cite.html}.` };
    }
    // the page's own "Copy citation" button asks for the pin of the current selection in this opinion
    if (window.LexCite) LexCite.pinSource = () => {
      if (!root.isConnected) return '';
      const s = getSelection();
      if (!s || s.isCollapsed || !s.rangeCount) return '';
      const r = s.getRangeAt(0);
      return root.querySelector('.op-text').contains(r.commonAncestorContainer) ? pinFor(r) : '';
    };
    function hideQ() { if (qbtn) qbtn.hidden = true; }
    function onSel() {
      if (!document.body.contains(root)) { document.removeEventListener('selectionchange', selWatch); hideQ(); return; }
      const s = getSelection();
      if (!s || s.isCollapsed || !s.rangeCount) return hideQ();
      const r = s.getRangeAt(0), box = root.querySelector('.op-text');
      if (!box.contains(r.commonAncestorContainer) || r.toString().trim().length < 3) return hideQ();
      if (!qbtn) {
        qbtn = document.createElement('div'); qbtn.className = 'op-quote'; qbtn.hidden = true;
        qbtn.innerHTML = '<button type="button" data-q="quote">❝ Copy quote with citation</button><button type="button" data-q="cite" title="Copy the citation with the page this passage is on">Pin cite</button><button type="button" data-q="link" title="Copy a link to this passage">Link</button><button type="button" data-q="proj" title="Keep this quotation, with its citation and a link, in one of your research projects">+ Project</button>';
        qbtn.addEventListener('mousedown', e => e.preventDefault());   // keep the selection
        qbtn.addEventListener('click', e => {
          const b = e.target.closest('[data-q]'); if (!b) return;
          const s2 = getSelection(); if (!s2 || !s2.rangeCount) return;
          const r2 = s2.getRangeAt(0);
          if (b.dataset.q === 'link') {
            const p = [...root.querySelectorAll(`#op${cur} p`)].find(el => r2.intersectsNode(el));
            if (!p) { showPop(b, 'Select a passage in the opinion body.'); return; }
            const hit = passage(d, selectedText(r2));
            const exact = !hit.error && hit.oi === cur;
            const url = exact ? location.origin + location.pathname + passageHref(window.lcRoute().split('?')[0], hit)
              : linkWith('para', p.id.split('-p')[1]);
            const label = exact ? 'passage' : 'paragraph';
            const reason = exact ? '' : 'No unique passage link. ';
            copyText(url).then(ok => { showPop(b, reason + (ok ? `Copied a link to this ${label}.` : `Link to this ${label}: <span class="op-qtext">${esc(url)}</span>`)); if (ok) hidePop(3000); });
            return;
          }
          if (b.dataset.q === 'proj') {
            // keep the quotation in a research project (cl-folders projects[].quotes; shown and exported by app-projects.js)
            const FK = 'cl-folders';
            let F; try { F = JSON.parse(localStorage.getItem(FK)) || {}; } catch (err) { F = {}; }
            const P = F.projects || [];
            const q = quoteFor(r2), hit = passage(d, selectedText(r2));
            const pp = [...root.querySelectorAll(`#op${cur} p`)].find(el => r2.intersectsNode(el));
            const full = !hit.error && hit.oi === cur ? passageHref(window.lcRoute().split('?')[0], hit) : pp ? linkWith('para', pp.id.split('-p')[1]) : window.lcRoute();
            const h = String(full).replace(location.origin + location.pathname, '');
            if (!P.length) { showPop(b, 'You have no research projects yet. <a href="#/saved?tab=projects">Create one in My list →</a>'); return; }
            showPop(b, `<b>Add this quotation to</b><div class="op-projs">${P.slice(0, 12).map((x, i) => `<button type="button" data-addq="${i}">${esc(x.name)}</button>`).join('')}</div>`);
            pop.querySelectorAll('[data-addq]').forEach(btn => btn.addEventListener('click', () => {
              let G; try { G = JSON.parse(localStorage.getItem(FK)) || {}; } catch (err) { G = {}; }
              const x = (G.projects || []).find(y => y.id === P[+btn.dataset.addq].id);
              if (!x) { showPop(btn, 'That project changed in another tab. Reload and try again.'); return; }
              x.quotes = [{ t: q.text, c: q.cite.slice(q.text.length + 3).replace(/\.$/, ''), h, at: Date.now() }, ...(x.quotes || [])].slice(0, 300);
              try { localStorage.setItem(FK, JSON.stringify(G)); } catch (err) { showPop(btn, 'Could not save: this browser’s storage is full or blocked.'); return; }
              showPop(btn, `Added to <a href="#/saved?tab=projects&id=${encodeURIComponent(x.id)}">${esc(x.name)}</a>.`); hidePop(3500);
            }));
            return;
          }
          if (b.dataset.q === 'cite') {
            const pin = pinFor(r2), ct = citeWith(pin);
            copyRich(ct).then(ok => { showPop(b, `${ok ? 'Copied' : 'Copy this'}: <span class="op-qtext">${ct.html}</span>${pin ? '' : '<br><small>No page number found for this passage.</small>'}`); if (ok) hidePop(4000); });
            return;
          }
          const q = quoteFor(r2);
          copyRich({ text: q.cite, html: q.html }).then(ok => { showPop(b, `${ok ? 'Copied' : 'Copy this'}: <span class="op-qtext">${esc(ok && q.cite.length > 260 ? q.cite.slice(0, 120) + ' … ' + q.cite.slice(-120) : q.cite)}</span>`); if (ok) hidePop(4000); });
        });
        document.body.appendChild(qbtn);
      }
      const rect = r.getBoundingClientRect();
      qbtn.hidden = false;
      const w = qbtn.offsetWidth;
      qbtn.style.left = Math.max(8, Math.min(rect.left + rect.width / 2 - w / 2, innerWidth - w - 8)) + scrollX + 'px';
      qbtn.style.top = (rect.bottom + 10 + 40 < innerHeight ? rect.bottom + 10 : Math.max(8, rect.top - 44)) + scrollY + 'px';
    }
    function selWatch() { clearTimeout(selTimer); selTimer = setTimeout(onSel, 250); }
    document.addEventListener('selectionchange', selWatch);
    window.addEventListener('hashchange', hideQ);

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
    // a court of appeals citation the site has no opinion for: later courts' words about it (app-older.js)
    const olderKey = a => { const m = a && a.classList.contains('op-circ') && /courtlistener\.com\/c\/(F\.(?:2d|3d|4th))\/(\d+)\/(\d+)\/$/.exec(a.href); return m ? `${m[2]}-${m[1]}-${m[3]}` : ''; };
    const olderCard = a => window.LexCore.loadScriptOnce('app-older.js').then(() => window.LexOlder.card(olderKey(a), a.href));
    let olderT = 0;
    root.addEventListener('mouseover', e => {
      const a = e.target.closest && e.target.closest('a.op-cite');
      clearTimeout(olderT);
      if (a && canHover && popFor === a) clearTimeout(popTimer);
      else if (canHover && olderKey(a)) olderT = setTimeout(() => olderCard(a).then(c => { if (c.found && a.matches(':hover')) showPop(a, c.html); }).catch(() => {}), 220);
      if (a && canHover && !a.closest('.op-toa')) { const h = cardFor(a); if (h) showPop(a, h); }
    });
    root.addEventListener('mouseout', e => { if (e.target.closest && e.target.closest('a.op-cite') && canHover) hidePop(250); });
    root.addEventListener('click', e => {
      const t = e.target;
      const cite = t.closest('a.op-cite');
      if (cite && !canHover && !cite.closest('.op-toa')) {
        const h = cardFor(cite);
        if (!h && olderKey(cite) && popFor !== cite) {
          e.preventDefault();
          showPop(cite, '<div class="m">Looking up the decision…</div>');
          olderCard(cite).then(c => { if (popFor === cite) showPop(cite, c.html); }).catch(() => { if (popFor === cite) showPop(cite, `<a href="${esc(cite.href)}" target="_blank" rel="noopener">Read it on CourtListener ↗</a>`); });
          return;
        }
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
        const ct = ctx.citeFor ? citeWith(isReporter ? pg.dataset.pg : '') : null;
        const pin = ct ? ct.text : `${baseCite}, ${pg.dataset.pg}`;
        const more = `<div class="op-pglink"><button type="button" data-pglink="${esc(pg.dataset.pg)}">Copy a link to this page</button></div>`;
        const wire = () => { const b = pop && pop.querySelector('[data-pglink]'); if (b) b.addEventListener('click', () => copyText(pageHref(b.dataset.pglink)).then(ok => { b.textContent = ok ? 'Link copied' : pageHref(b.dataset.pglink); hidePop(2500); })); };
        (ct ? copyRich(ct) : copyText(pin)).then(ok => { showPop(pg, `${ok ? 'Copied pin cite' : 'Pin cite'}: ${ct ? ct.html : `<b>${esc(pin)}</b>`}${more}`); wire(); hidePop(6000); });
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
    document.addEventListener('click', e => { if (pop && !pop.hidden && !e.target.closest('.op-reader') && !e.target.closest('.op-pop') && !e.target.closest('.op-quote')) hidePop(); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape') hidePop(); });
    window.addEventListener('hashchange', () => { if (pop) pop.hidden = true; });
  }

  /* Second-pass authority linkifier: links every remaining U.S.C., C.F.R., Stat., Fed. Reg.,
     Federalist (1-85), and F. / F.2d / F.3d / F.4th citation inside already-rendered text nodes.
     Never alters existing <a> links, page markers, footnotes, or paragraph offsets. */
  const AUTH_RE = new RegExp([
    /\b(\d{1,2}a?)\s*U\.\s*S\.\s*C\.\s*(?:§§?\s*)?(\d+[a-zA-Z]?(?:[-–]\d+[a-zA-Z]?)?)(?![\w-])/.source,
    /\b([1-9]|[1-4]\d|50)\s*C\.\s*F\.\s*R\.\s*(?:§§?\s*|parts?\s+)?(\d+[A-Za-z]?)(?:\.(\d[\w.-]*?))?(?=[\s,;:)\]]|\.(?:\s|$)|$)/.source,
    /\b(\d{1,3})\s*Stat\.\s*(\d{1,5})\b/.source,
    /\b(\d{1,3})\s*(?:Fed\.\s*Reg\.|FR)\s*(\d{1,6})\b/.source,
    /\b(?:The\s+)?Federalist\s+(?:No\.\s*)?(\d{1,2})\b/.source,
    /\b(\d{1,4})\s*F\.\s*(2d|3d|4th)?\s*(\d{1,5})\b/.source
  ].join('|'), 'g');

  /* "cited 4×" beside a page number: the later Supreme Court opinions that cite that page, each with the sentence it cites the page
     for (site-data/page-cites, scripts/build_page_citator.py). Opens under the paragraph. */
  const PC_WHO = { m: 'Opinion of the Court', c: 'Concurrence', d: 'Dissent', x: 'Concurring or dissenting in part' };
  function pageShard(id) { let h = 0; for (const ch of id) h = (h * 31 + ch.charCodeAt(0)) % 65521; return h % 512; }   // same sum as shard() there
  function pageCites(root, c) {
    const C = window.LexCore, n = pageShard(c.id || '');
    if (!C || !C.bulkUrl) return;
    C.loadScriptOnce(C.bulkUrl(`page-cites/${n}.js`)).then(() => {
      const P = ((window.PAGE_CITES || {})[n] || {})[c.id];
      if (!P || !root.isConnected) return;
      root.querySelectorAll('.op-text .op-pg').forEach(el => {
        const pg = el.dataset.pg, r = P[pg];
        if (!r || el.closest('.op-notes') || el.nextElementSibling?.classList.contains('op-pgcit')) return;
        el.insertAdjacentHTML('afterend', `<button type="button" class="op-pgcit" data-pc="${esc(pg)}" aria-expanded="false" title="${r[0]} later Supreme Court decision${r[0] === 1 ? ' cites' : 's cite'} page ${esc(pg)}">cited ${r[0]}×</button>`);
      });
      root.addEventListener('click', e => {
        const b = e.target.closest('[data-pc]');
        if (!b) return;
        const at = b.closest('p, h3'), old = root.querySelector('.op-pgbox'), mine = old && old.dataset.for === b.dataset.pc;
        if (old) { old.remove(); root.querySelectorAll('[data-pc][aria-expanded="true"]').forEach(x => x.setAttribute('aria-expanded', 'false')); }
        if (mine) return;
        const r = P[b.dataset.pc], box = document.createElement('aside');
        box.className = 'op-pgbox'; box.dataset.for = b.dataset.pc; b.setAttribute('aria-expanded', 'true');
        box.innerHTML = '<p class="m">Loading…</p>'; at.after(box);
        C.casesOf(r[1].map(x => x[0])).then(S => {
          const by = new Map(S.cases.map(x => [x.id, x]));
          box.innerHTML = `<div class="op-pgh"><b>Later decisions citing page ${esc(b.dataset.pc)}</b> <span class="m">${r[0]}</span><button type="button" class="linkish" data-pcx>Close</button></div>
            <ul>${r[1].map(([id, k, s, p]) => { const x = by.get(id); return x ? `<li><a href="#/case/${esc(id)}${p ? `?tab=opinion&pg=${esc(p)}` : ''}"><b>${esc(x.n)}</b></a> <span class="m">${[esc(C.usCit(x) || ''), esc(String(x.y || '')), esc(PC_WHO[k] || '')].filter(Boolean).join(' · ')}</span>${s ? `<blockquote>${esc(s)}</blockquote>` : ''}</li>` : ''; }).join('')}</ul>
            <p class="m">${r[1].length < r[0] ? `Showing ${r[1].length} of ${r[0]}, the Court’s own opinions and most-cited decisions first. ` : ''}Each sentence is the one that cites the page; read it in context.</p>`;
          box.querySelector('[data-pcx]').onclick = () => { box.remove(); b.setAttribute('aria-expanded', 'false'); b.focus(); };
        }).catch(() => { box.innerHTML = '<p class="m">This could not load. Try again.</p>'; });
      });
    }).catch(() => {});
  }

  function linkMoreAuthorities(root, ctx) {
    const body = root && root.querySelector('.op-text');
    if (!body) return;
    const walker = document.createTreeWalker(body, NodeFilter.SHOW_TEXT);
    const nodes = [];
    for (let n; (n = walker.nextNode());) {
      const p = n.parentElement;
      if (!p || p.closest('a,button,.op-pg,.op-pgcit,.op-fn,script,style,summary,h3')) continue;
      if (n.nodeValue && n.nodeValue.length > 4) nodes.push(n);
    }
    const fedLinks = [];   // [{ a, rep, vol, pg }]
    const repsNeeded = new Set();
    for (const node of nodes) {
      const text = node.nodeValue;
      AUTH_RE.lastIndex = 0;
      if (!AUTH_RE.test(text)) continue;
      AUTH_RE.lastIndex = 0;
      const frag = document.createDocumentFragment();
      let last = 0, m;
      while ((m = AUTH_RE.exec(text))) {
        const hit = m[0];
        let a = null;
        if (m[1] && m[2]) {
          // U.S.C.
          a = document.createElement('a');
          a.className = 'op-cite op-s op-auto';
          a.href = `#/code/${m[1].toLowerCase()}/${m[2].replace('–', '-')}`;
        } else if (m[3] && m[4] && +m[3] !== 35) {
          // C.F.R. (Title 35 is reserved)
          a = document.createElement('a');
          a.className = 'op-cite op-r op-auto';
          const sec = m[5] ? `?s=${encodeURIComponent(m[4] + '.' + m[5])}` : '';
          a.href = `#/code/cfr/${m[3]}/${encodeURIComponent(m[4])}${sec}`;
        } else if (m[6] && m[7]) {
          // Statutes at Large
          a = document.createElement('a');
          a.className = 'op-cite op-stat op-auto';
          a.href = `https://www.govinfo.gov/link/statute/${m[6]}/${m[7]}`;
          a.target = '_blank'; a.rel = 'noopener';
        } else if (m[8] && m[9]) {
          // Federal Register
          a = document.createElement('a');
          a.className = 'op-cite op-fr op-auto';
          a.href = `https://www.govinfo.gov/link/fr/${m[8]}/${m[9]}`;
          a.target = '_blank'; a.rel = 'noopener';
        } else if (m[10]) {
          // The Federalist (1..85)
          const num = +m[10];
          if (num >= 1 && num <= 85) {
            a = document.createElement('a');
            a.className = 'op-cite op-fed op-auto';
            a.href = `#/library/federalist/${num}`;
          }
        } else if (m[11] && m[13]) {
          // Federal Reporter: F., F.2d, F.3d, F.4th
          const suf = m[12] || '';
          const repSlug = suf ? 'F.' + suf : 'F.';
          a = document.createElement('a');
          a.className = 'op-cite op-circ op-auto';
          a.href = `https://www.courtlistener.com/c/${repSlug}/${m[11]}/${m[13]}/`;
          a.target = '_blank'; a.rel = 'noopener';
          if (suf) {
            const key = 'f' + suf;
            fedLinks.push({ a, key, vol: m[11], pg: +m[13] });
            repsNeeded.add(key);
          }
        }
        if (!a) continue;
        if (m.index > last) frag.appendChild(document.createTextNode(text.slice(last, m.index)));
        a.textContent = hit;
        frag.appendChild(a);
        last = m.index + hit.length;
      }
      if (last === 0) continue;
      if (last < text.length) frag.appendChild(document.createTextNode(text.slice(last)));
      node.parentNode.replaceChild(frag, node);
    }
    // Upgrade F.2d / F.3d / F.4th links to internal #/circuit/<court>/<year>/<id> pages when present
    if (fedLinks.length && ctx && ctx.loadScriptOnce) {
      repsNeeded.forEach(rep => {
        ctx.loadScriptOnce(`data/circuit-cites/${rep}.js`).then(() => {
          if (!root.isConnected) return;
          const tbl = (window.CIRCUIT_CITES || {})[rep];
          if (!tbl || !tbl.v || !tbl.f) return;
          const hits = [];
          const filesNeeded = new Set();
          for (const x of fedLinks) {
            if (x.key !== rep) continue;
            const list = tbl.v[x.vol];
            if (!list) continue;
            const ent = list.find(r => r[0] === x.pg);
            if (!ent) continue;
            const fk = tbl.f[ent[1]];
            if (!fk) continue;
            hits.push({ a: x.a, fk, idx: ent[2] });
            filesNeeded.add(fk);
          }
          filesNeeded.forEach(fk => {
            ctx.loadScriptOnce(`data/circuit-index/${fk}.js`).then(() => {
              if (!root.isConnected) return;
              const arr = (window.CIRCUIT_IX || {})[fk];
              if (!arr) return;
              const dash = fk.lastIndexOf('-');
              const court = fk.slice(0, dash), yr = fk.slice(dash + 1);
              for (const h of hits) {
                if (h.fk !== fk) continue;
                const row = arr[h.idx];
                if (!row || !row.i) continue;
                h.a.href = `#/circuit/${court}/${yr}/${row.i}`;
                h.a.removeAttribute('target');
                h.a.removeAttribute('rel');
              }
            }).catch(() => {});
          });
        }).catch(() => {});
      });
    }
  }

  window.LC_OPINION = {
    async verify(id, text, ctx) {
      await ctx.loadData('op-index', 'OPINION_INDEX');
      if (!this.has(id)) return { error: 'Opinion text unavailable.' };
      const d = await opinionData(id, ctx), hit = passage(d, text);
      if (hit.error) return hit;
      const o = d.ops[hit.oi], path = '#/case/' + id;
      const page = hit.page;
      return {
        href: passageHref(path, hit), label: kindOf(o), author: byline(o),
        src: d.src, cite: d.cite, pg: page && page.pg,
        pageHref: page && path + '?' + new URLSearchParams({ tab: 'opinion', op: page.oi, pg: page.pg })
      };
    },
    // the reporter cite in the opinion file ("609 U.S. 958"), which can be newer than the case list
    async cite(id, ctx) { const d = await opinionData(id, ctx); return d.cite || ''; },
    // the opinion record, for the table of authorities (app-toa.js)
    data(id, ctx) { return Promise.all([opinionData(id, ctx), ctx.loadData('statute-refs', 'STATUTE_REFS').catch(() => null)]).then(([d]) => d); },
    has(id) { const ix = window.OPINION_INDEX || {}; return (ix.ids || []).includes(id) || (ix.r2 || []).includes(id); },
    show(panel, c, ctx) {
      panel.innerHTML = '<p class="muted-line"><span class="spinner sm"></span> Loading the opinion…</p>';
      const dec = Math.floor((parseInt(String(c.y || '').slice(0, 4), 10) || 0) / 10) * 10;
      const names = ctx.file || !dec ? null : ctx.loadScriptOnce(`data/op-who/${dec}.js`).catch(() => {});
      const need = [Promise.all([opinionData(c.id, ctx), names]).then(([d]) => {
        const W = (window.OP_WHO || {})[c.id];
        if (W && W.length === d.ops.length) d.ops.forEach((o, i) => { if (W[i][1]) o.who = W[i][1]; });
        return d;
      })];
      need.push(ctx.loadData('statute-refs', 'STATUTE_REFS').catch(() => null));
      return Promise.all(need).then(([d]) => {
        Reader(panel, c, d, ctx);
        // "Changed since the slip opinion" note (app-revisions.js), for cases with a slip-to-print comparison
        if (ctx.loadData && ctx.loadScriptOnce) ctx.loadData('revisions-index', 'REVISIONS_INDEX').then(ix => {
          if (!ix || !ix.cases || !ix.cases[c.id]) return;
          return ctx.loadScriptOnce('app-revisions.js').then(() => window.LexRevisions && window.LexRevisions.mount(panel.querySelector('.op-reader'), c, ctx));
        }).catch(() => {});
      }).catch(() => { panel.innerHTML = `<p class="muted-line">${esc(ctx.fallback || "The opinion couldn't be loaded. It is on the Overview tab as a PDF.")}</p>`; });
    }
  };
})();
