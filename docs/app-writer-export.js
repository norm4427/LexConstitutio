/* The article writer's Export view (app-writer.js loads it): a law review manuscript as a PDF, with each footnote at the foot
   of the page that cites it, and as a Word file with real footnotes.
   Format (the Texas Law Review and Virginia Law Review Note rules the mockup followed): US Letter, 1-inch margins, Times 12
   pt double-spaced text, 10 pt single-spaced footnotes at the foot of each page, page numbers at the bottom right, Bluebook
   footnotes, an optional cover page with the abstract and a table of contents, and the author's name left off for anonymous
   review.
   - model(L): the draft as blocks of styled runs (bold, italic, underline, small caps, footnote references) and notes.
   - layout(model, measure, opts): pure line breaking and page filling. A body line goes on a page only with the start of each
     note it cites (at least two lines, or all of a shorter note); the rest of a long note runs on at the foot of the next page.
     Headings stay with the line after them. The cover is laid out after the body, so its contents give real page numbers.
   - pdf(model, opts): pdf-lib (docs/vendor/pdf-lib, MIT, loaded only here) with the standard Times fonts, drawn from layout().
     The preview renders that same PDF with the site's PDF.js.
   - docx(model, opts): WordprocessingML written here and zipped (stored, no compression): footnotes as Word footnotes,
     styles for the text, headings, block quotes and notes, a footer page number, and a table of contents field that Word
     fills in when the file opens.
   Pure parts are exported as LexWriterExport._test. */
(function () {
  'use strict';
  if (typeof window === 'undefined' || window.LexWriterExport) return;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  /* ------------------------------------------------------------ the draft as a model */
  // blocks: [{k: 'p'|'h2'|'h3'|'quote'|'li', ind (indent steps), align, mark ('•' or '3.'), runs}], notes: {n: runs}
  function fromDom(ed, noteBox, order) {
    const blocks = [];
    const runsOf = (el, base, notes) => {
      const out = [];
      const walk = (n, st) => {
        if (n.nodeType === 3) { const t = n.data.replace(/\u200B/g, ''); if (t) out.push(Object.assign({ t }, st)); return; }
        if (n.nodeType !== 1) return;
        const tag = n.tagName;
        if (tag === 'SUP' && n.classList.contains('fn')) { const k = order.indexOf(n.dataset.id); if (k >= 0) out.push({ ref: k + 1 }); return; }
        if (tag === 'BR') { out.push(Object.assign({ t: '\n' }, st)); return; }
        if (!notes && /^(UL|OL|P|H2|H3|BLOCKQUOTE|LI)$/.test(tag)) return;   // nested blocks are their own blocks
        const s = Object.assign({}, st);
        if (tag === 'B' || tag === 'STRONG') s.b = true;
        if (tag === 'I' || tag === 'EM') s.i = true;
        if (tag === 'U') s.u = true;
        if (n.classList && n.classList.contains('sc')) s.sc = true;
        for (const c of n.childNodes) walk(c, s);
      };
      for (const c of el.childNodes) walk(c, base || {});
      return out;
    };
    const ind = el => Math.round((parseFloat(el.style && el.style.marginLeft) || 0) / 2.5);
    const visit = (el, depth) => {
      if (el === ed) {   // text typed straight into the editor, outside any paragraph, is a paragraph of its own
        let loose = [];
        const flush = () => { if (!loose.length) return; const p = document.createElement('p'); loose.forEach(n => p.appendChild(n.cloneNode(true))); blocks.push({ k: 'p', ind: 0, align: '', runs: runsOf(p) }); loose = []; };
        for (const n of [...el.childNodes]) {
          if (n.nodeType === 1 && /^(UL|OL|P|H2|H3|BLOCKQUOTE|DIV)$/.test(n.tagName)) { flush(); visitOne(n, depth); }
          else loose.push(n);
        }
        flush();
        return;
      }
      for (const n of el.children) visitOne(n, depth);
    };
    const visitOne = (n, depth) => {
      {
        const tag = n.tagName;
        if (tag === 'UL' || tag === 'OL') {
          let k = 0;
          for (const li of n.children) {
            if (li.tagName !== 'LI') continue;
            k++;
            blocks.push({ k: 'li', ind: depth, mark: tag === 'OL' ? k + '.' : '•', align: li.style.textAlign || '', runs: runsOf(li) });
            visit(li, depth + 1);
          }
        } else if (/^(P|H2|H3|BLOCKQUOTE|DIV)$/.test(tag)) {
          const k = tag === 'H2' ? 'h2' : tag === 'H3' ? 'h3' : tag === 'BLOCKQUOTE' ? 'quote' : 'p';
          blocks.push({ k, ind: ind(n), align: n.style.textAlign || '', runs: runsOf(n) });
        }
      }
    };
    visit(ed, 0);
    const notes = {};
    order.forEach((id, k) => { const b = noteBox(id); notes[k + 1] = b ? runsOf(b, {}, true) : []; });
    return { blocks: blocks.filter(b => b.runs.some(r => r.ref || (r.t && r.t.trim()))), notes };
  }
  // a title in capitals keeps "v." in lower case, as case names do
  const caps = t => winAnsi(t).toUpperCase().replace(/ V\. /g, ' v. ');
  const plainOf = runs => runs.map(r => r.t || '').join('').replace(/\s+/g, ' ').trim();

  /* ------------------------------------------------------------ text the standard PDF fonts can draw (WinAnsi) */
  const WIN = new Set([...'€‚ƒ„…†‡ˆ‰Š‹ŒŽ‘’“”•–—˜™š›œžŸ']);
  const MAP = { '\u2010': '-', '\u2011': '-', '\u2012': '–', '\u2015': '—', '\u2212': '-', '\u00A0': ' ', '\u2009': ' ', '\u202F': ' ', '\u2002': ' ', '\u2003': ' ', '\t': ' ', '\u2032': "'", '\u2033': '"', '\u2026': '…', '\u2018': '‘', '\u2019': '’' };
  function winAnsi(s) {
    let o = '';
    for (const ch of String(s).normalize('NFC')) {
      const c = ch.codePointAt(0);
      if (MAP[ch] != null) o += MAP[ch];
      else if ((c >= 0x20 && c <= 0x7E) || (c >= 0xA0 && c <= 0xFF) || WIN.has(ch)) o += ch;
      else if (c === 0x200B || c === 0xFEFF) continue;
      else o += (ch.normalize('NFD')[0].codePointAt(0) < 0x80 ? ch.normalize('NFD')[0] : '?');
    }
    return o;
  }

  /* ------------------------------------------------------------ layout */
  const PAGE = { w: 612, h: 792, m: 72 };
  const BODY = { size: 12, lead: 24 }, NOTE = { size: 10, lead: 11.5 }, QUOTE = { size: 12, lead: 14 };
  // small caps: lower-case letters drawn as capitals at 80%
  function pieces(seg) {
    if (!seg.sc) return [{ t: seg.t, k: 1 }];
    const out = [];
    for (const part of seg.t.match(/[a-z]+|[^a-z]+/g) || []) out.push(/[a-z]/.test(part) ? { t: part.toUpperCase(), k: 0.8 } : { t: part, k: 1 });
    return out;
  }
  const segWidth = (seg, measure) => pieces(seg).reduce((w, p) => w + measure(p.t, seg, seg.size * p.k), 0);

  // runs -> words: [{segs, w, sp (width of the space after), br (forced line break after)}]
  function words(runs, size, measure) {
    const out = [];
    let cur = null;
    const push = () => { if (cur && cur.segs.length) out.push(cur); cur = null; };
    const add = seg => { if (!cur) cur = { segs: [], w: 0, sp: 0 }; seg.w = segWidth(seg, measure); cur.segs.push(seg); cur.w += seg.w; };
    for (const r of runs) {
      if (r.ref != null) { add({ t: r.label || String(r.ref), size: Math.round(size * 0.65 * 10) / 10, rise: size * 0.38, b: false, i: false, ref: r.ref, label: r.label }); continue; }
      const t = winAnsi(r.t || '');
      for (const part of t.split(/(\s+)/)) {
        if (!part) continue;
        if (/^\s+$/.test(part)) {
          if (cur) { cur.sp = measure(' ', r, size); if (/\n/.test(r.t || '') && /\n/.test(part)) cur.br = true; }
          else if (/\n/.test(part) && out.length) out[out.length - 1].br = true;
          push();
          continue;
        }
        add({ t: part, size, b: !!r.b, i: !!r.i, u: !!r.u, sc: !!r.sc });
      }
    }
    push();
    return out;
  }
  // words -> lines within a width; first line may start further in (a paragraph's indent or a note's number)
  function breakLines(ws, width, first, measure) {
    const lines = [];
    let line = [], w = 0, avail = width - (first || 0);
    const done = (last) => { lines.push({ words: line, nat: w, avail, last, x0: lines.length ? 0 : (first || 0) }); line = []; w = 0; avail = width; };
    for (const wd of ws) {
      if (wd.w > avail && !line.length) {   // a word longer than the line (a long link): cut it by characters
        let segs = [];
        for (const s of wd.segs) for (const ch of s.t) segs.push(Object.assign({}, s, { t: ch, w: segWidth(Object.assign({}, s, { t: ch }), measure) }));
        let part = { segs: [], w: 0, sp: 0 };
        for (const s of segs) { if (part.w + s.w > avail && part.segs.length) { line.push(part); w = part.w; done(false); part = { segs: [], w: 0, sp: 0 }; } part.segs.push(s); part.w += s.w; }
        part.sp = wd.sp; part.br = wd.br; line.push(part); w = part.w; if (wd.br) done(true); continue;
      }
      const lastSp = line.length ? line[line.length - 1].sp : 0;
      if (line.length && w + lastSp + wd.w > avail) done(false);
      if (line.length) w += line[line.length - 1].sp;
      line.push(wd); w += wd.w;
      if (wd.br) done(true);
    }
    if (line.length || !lines.length) done(true);
    return lines;
  }
  const refsIn = line => line.words.flatMap(wd => wd.segs.filter(s => s.ref != null && !s.label).map(s => s.ref));

  // a block -> lines with their leading, left edge and alignment
  function blockLines(b, measure) {
    const ind = (b.ind || 0) * 36, W = PAGE.w - 2 * PAGE.m;
    let runs = b.runs.slice();
    // a tab typed at the start of a paragraph is the first-line indent the layout adds anyway
    if (runs[0] && runs[0].t) runs[0] = Object.assign({}, runs[0], { t: runs[0].t.replace(/^[\t ]+/, '') });
    if (b.k === 'h2' || b.k === 'h3') runs = runs.map(r => r.ref != null ? r : Object.assign({}, r, { b: true, i: b.k === 'h3' ? true : r.i }));
    const spec = b.k === 'abs' ? { size: QUOTE.size, lead: QUOTE.lead, left: ind, right: 0, first: 0, align: b.align || 'both' }
      : b.k === 'quote' ? { size: QUOTE.size, lead: QUOTE.lead, left: 36 + ind, right: 36, first: 0, align: b.align || 'both', before: 0, after: 12 }
      : b.k === 'li' ? { size: BODY.size, lead: BODY.lead, left: 36 + ind + 18, right: 0, first: 0, align: b.align || 'left', mark: b.mark }
      : b.k === 'h2' ? { size: BODY.size, lead: BODY.lead, left: ind, right: 0, first: 0, align: 'center', keep: true }
      : b.k === 'h3' ? { size: BODY.size, lead: BODY.lead, left: ind, right: 0, first: 0, align: b.align || 'left', keep: true }
      : { size: BODY.size, lead: BODY.lead, left: ind, right: 0, first: b.align === 'center' || b.align === 'right' ? 0 : 36, align: b.align || 'both' };
    const ls = breakLines(words(runs, spec.size, measure), W - spec.left - spec.right, spec.first, measure);
    return ls.map((l, i) => Object.assign(l, { lead: spec.lead, left: spec.left, align: spec.align, mark: i === 0 ? spec.mark : null, size: spec.size,
      keep: spec.keep && i === ls.length - 1, after: i === ls.length - 1 ? spec.after || 0 : 0, before: i === 0 ? spec.before || 0 : 0 }));
  }
  function noteLines(runs, label, measure) {
    const W = PAGE.w - 2 * PAGE.m;
    const r = [{ ref: 0, label: String(label) }, { t: ' ' }, ...runs];
    return breakLines(words(r, NOTE.size, measure), W, 18, measure).map(l => Object.assign(l, { lead: NOTE.lead, left: 0, align: 'both', size: NOTE.size }));
  }

  /* layout(model, measure, {cover, anon, title, author, authorNote, abstract}) ->
     {pages: [{body: [line...], notes: [line...], num}], toc: [[text, level, page]]}. Each placed line has y (its top, from the
     page's top edge). */
  function layout(model, measure, o) {
    o = o || {};
    const H = PAGE.h - 2 * PAGE.m, SEP = 20;   // the space for the note separator and the gap above it
    const pages = [], toc = [];
    const notesOf = {};
    for (const [n, runs] of Object.entries(model.notes || {})) notesOf[n] = noteLines(runs, n, measure);
    const items = [];
    // the title at the top of the first page of text
    if (o.title) { items.push(...blockLines({ k: 'h2', runs: [{ t: caps(o.title), b: true }] }, measure)); items[items.length - 1].after = 12; items[items.length - 1].keep = false; }
    for (const b of model.blocks) {
      const ls = blockLines(b, measure);
      if (b.k === 'h2' || b.k === 'h3') ls[0].toc = [plainOf(b.runs), b.k === 'h2' ? 1 : 2];
      items.push(...ls);
    }
    let page = null, used = 0, carry = [];
    const nh = ls => ls.reduce((h, l) => h + l.lead, 0);
    const open = () => {
      page = { body: [], notes: [], num: pages.length + 1 };
      pages.push(page); used = 0;
      // the rest of a note begun on the page before
      if (carry.length) {
        let room = H - SEP - NOTE.lead * 0, take = 0, h = 0;
        while (take < carry.length && h + carry[take].lead <= room) { h += carry[take].lead; take++; }
        page.notes.push(...carry.slice(0, take).map(l => Object.assign({}, l, { cont: true })));
        carry = carry.slice(take);
      }
    };
    const notesH = () => page.notes.length ? nh(page.notes) + SEP : 0;
    open();
    for (let i = 0; i < items.length; i++) {
      const L = items[i];
      while (carry.length) open();   // pages of notes only, when a note is longer than a page
      const before = page.body.length ? L.before : 0;
      const fresh = refsIn(L).flatMap(n => notesOf[n] || []);
      const sep = (page.notes.length || fresh.length) ? SEP : 0;
      const need = used + before + L.lead + (L.keep && items[i + 1] ? items[i + 1].lead : 0);
      const all = need + sep + nh(page.notes) + nh(fresh);
      let take = fresh.length;
      if (all > H) {
        // the line with the start of its notes (two lines, or a shorter note whole), the rest on the next page
        const firstNote = refsIn(L).map(n => (notesOf[n] || []).length).find(x => x > 0) || 0;
        const minK = fresh.length ? Math.min(2, firstNote) : 0;
        const room = H - need - sep - nh(page.notes);
        let k = 0, h = 0;
        while (k < fresh.length && h + fresh[k].lead <= room) { h += fresh[k].lead; k++; }
        if (room >= 0 && fresh.length && k >= minK && page.body.length) take = k;
        else if (page.body.length) { open(); i--; continue; }
        else { take = Math.max(minK, k); }   // nothing fits on an empty page: put it there anyway
      }
      used += before;
      page.body.push(Object.assign({}, L, { y: used }));
      used += L.lead + L.after;
      if (L.toc) toc.push([L.toc[0], L.toc[1], page.num]);
      page.notes.push(...fresh.slice(0, take));
      carry = fresh.slice(take);
    }
    while (carry.length) open();
    // notes sit at the foot of the page: y from the top of the text area
    for (const p of pages) {
      let y = H - nh(p.notes);
      p.sepY = p.notes.length ? y - 8 : null;
      p.sepFull = p.notes.length && p.notes[0].cont;
      for (const l of p.notes) { l.y = y; y += l.lead; }
    }
    // cover: title, author (with its starred note), abstract, contents
    let cover = null;
    if (o.cover) {
      const cl = [];
      const add = (b, after) => { const ls = blockLines(b, measure); if (after) ls[ls.length - 1].after = after; cl.push(...ls); };
      add({ k: 'h2', runs: [{ t: caps(o.title || 'Untitled'), b: true }] }, 6);
      if (!o.anon && o.author) add({ k: 'abs', align: 'center', runs: [{ t: o.author }, ...(o.authorNote ? [{ ref: 0, label: '*' }] : [])] }, 18);
      else cl[cl.length - 1].after = 18;
      if (o.abstract) {
        add({ k: 'h3', runs: [{ t: 'Abstract' }] }, 0);
        for (const para of String(o.abstract).split(/\n\s*\n|\n/).filter(x => x.trim())) add({ k: 'abs', runs: [{ t: para.trim() }] }, 6);
        cl[cl.length - 1].after = 18;
      }
      if (toc.length) {
        add({ k: 'h3', runs: [{ t: 'Table of Contents' }] }, 4);
        for (const [t, lev, pg] of toc) {
          const ls = blockLines({ k: 'abs', runs: [{ t }], ind: lev === 1 ? 0 : 0.5, align: 'left' }, measure);
          ls.forEach((l, j) => { l.right = 30; if (j === ls.length - 1) l.page = String(pg); l.align = 'left'; l.after = j === ls.length - 1 ? 4 : 0; });
          cl.push(...ls);
        }
      }
      let y = 0;
      const pg = { body: [], notes: [], num: 0, cover: true };
      for (const l of cl) { pg.body.push(Object.assign({}, l, { y })); y += l.lead + l.after; }
      if (!o.anon && o.author && o.authorNote) {
        pg.notes = noteLines([{ t: o.authorNote }], '*', measure);
        let ny = H - nh(pg.notes); pg.sepY = ny - 8; for (const l of pg.notes) { l.y = ny; ny += l.lead; }
      }
      cover = pg;
    }
    return { pages, toc, cover };
  }

  /* ------------------------------------------------------------ drawing a laid-out page (shared by nothing else: PDF only) */
  function drawLine(page, l, topY, F, rgb) {
    const left = PAGE.m + (l.left || 0), avail = l.avail - (l.right || 0);
    const gaps = l.words.length - 1;
    let x = left + (l.x0 || 0), extra = 0;
    if (l.align === 'center') x = left + (avail - l.nat) / 2 + (l.x0 || 0);
    else if (l.align === 'right') x = left + avail - l.nat;
    else if (l.align === 'both' && !l.last && gaps > 0) extra = Math.max(0, (avail - l.nat) / gaps);
    const base = PAGE.h - PAGE.m - topY - l.lead + (l.lead - l.size) / 2 + l.size * 0.22;
    if (l.mark) { const f = F.r; page.drawText(winAnsi(l.mark), { x: left - 18, y: base, size: l.size, font: f, color: rgb }); }
    l.words.forEach((wd, k) => {
      for (const s of wd.segs) {
        let sx = x;
        for (const p of pieces(s)) {
          const f = s.b && s.i ? F.bi : s.b ? F.b : s.i ? F.i : F.r, size = s.size * p.k;
          page.drawText(p.t, { x: sx, y: base + (s.rise || 0), size, font: f, color: rgb });
          sx += f.widthOfTextAtSize(p.t, size);
        }
        if (s.u) page.drawLine({ start: { x, y: base - 1.5 }, end: { x: x + s.w, y: base - 1.5 }, thickness: 0.6, color: rgb });
        x += s.w;
      }
      if (k < l.words.length - 1) x += wd.sp + extra;
    });
    if (l.page != null) {   // contents: dotted leader and page number
      const f = F.r, pw = f.widthOfTextAtSize(l.page, l.size), right = PAGE.w - PAGE.m;
      const dots = Math.max(0, Math.floor((right - pw - 6 - (x + 6)) / f.widthOfTextAtSize('. ', l.size)));
      if (dots) page.drawText('. '.repeat(dots), { x: right - pw - 6 - dots * f.widthOfTextAtSize('. ', l.size), y: base, size: l.size, font: f, color: rgb });
      page.drawText(l.page, { x: right - pw, y: base, size: l.size, font: f, color: rgb });
    }
  }
  async function pdf(model, o) {
    const P = window.PDFLib;
    const doc = await P.PDFDocument.create();
    const F = { r: await doc.embedFont(P.StandardFonts.TimesRoman), b: await doc.embedFont(P.StandardFonts.TimesRomanBold),
      i: await doc.embedFont(P.StandardFonts.TimesRomanItalic), bi: await doc.embedFont(P.StandardFonts.TimesRomanBoldItalic) };
    const measure = (t, st, size) => (st.b && st.i ? F.bi : st.b ? F.b : st.i ? F.i : F.r).widthOfTextAtSize(t, size);
    const L = layout(model, measure, o), black = P.rgb(0, 0, 0);
    const draw = p => {
      const page = doc.addPage([PAGE.w, PAGE.h]);
      for (const l of p.body) drawLine(page, l, l.y, F, black);
      if (p.notes.length) {
        const y = PAGE.h - PAGE.m - p.sepY;
        page.drawLine({ start: { x: PAGE.m, y }, end: { x: PAGE.m + (p.sepFull ? PAGE.w - 2 * PAGE.m : 144), y }, thickness: 0.5, color: black });
        for (const l of p.notes) drawLine(page, l, l.y, F, black);
      }
      if (!p.cover) { const t = String(p.num), w = F.r.widthOfTextAtSize(t, 12); page.drawText(t, { x: PAGE.w - PAGE.m - w, y: 36, size: 12, font: F.r, color: black }); }
    };
    if (L.cover) draw(L.cover);
    L.pages.forEach(draw);
    doc.setTitle(o.title || 'Untitled');
    if (!o.anon && o.author) doc.setAuthor(o.author);
    doc.setCreator('Lex Constitutio article writer');
    doc.setProducer('Lex Constitutio (pdf-lib)');
    return { bytes: await doc.save(), layout: L };
  }

  /* ------------------------------------------------------------ Word (.docx) */
  const x = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, '');
  function wRuns(runs, noteBase) {
    return runs.map(r => {
      if (r.ref != null) return `<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteReference w:id="${r.ref}"/></w:r>`;
      const pr = (r.b ? '<w:b/>' : '') + (r.i ? '<w:i/>' : '') + (r.sc ? '<w:smallCaps/>' : '') + (r.u ? '<w:u w:val="single"/>' : '');
      return String(r.t || '').replace(/\u200B/g, '').split(/(\t|\n)/).map(p => p === '\t' ? `<w:r>${pr ? `<w:rPr>${pr}</w:rPr>` : ''}<w:tab/></w:r>` : p === '\n' ? '<w:r><w:br/></w:r>' : p ? `<w:r>${pr ? `<w:rPr>${pr}</w:rPr>` : ''}<w:t xml:space="preserve">${x(p)}</w:t></w:r>` : '').join('');
    }).join('');
  }
  const JC = { center: 'center', right: 'right', left: 'left', justify: 'both', both: 'both' };
  function docxParts(model, o) {
    const body = [];
    const star = !!(o.cover && !o.anon && o.author && o.authorNote), off = star ? 1 : 0;   // Word footnote ids follow their order in the file
    model = { blocks: model.blocks.map(b => Object.assign({}, b, { runs: b.runs.map(r => r.ref != null ? Object.assign({}, r, { ref: r.ref + off }) : r) })),
      notes: Object.fromEntries(Object.entries(model.notes).map(([n, r]) => [String(+n + off), r])) };
    if (o.cover) {
      body.push(`<w:p><w:pPr><w:pStyle w:val="Title"/></w:pPr>${wRuns([{ t: String(o.title || 'Untitled').toUpperCase().replace(/ V\. /g, ' v. ') }])}</w:p>`);
      if (!o.anon && o.author) body.push(`<w:p><w:pPr><w:jc w:val="center"/></w:pPr>${wRuns([{ t: o.author }])}${o.authorNote ? `<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteReference w:customMarkFollows="1" w:id="1"/><w:t>*</w:t></w:r>` : ''}</w:p>`);
      if (o.abstract) {
        body.push('<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:r><w:t>Abstract</w:t></w:r></w:p>');
        for (const para of String(o.abstract).split(/\n\s*\n|\n/).filter(s => s.trim())) body.push(`<w:p><w:pPr><w:pStyle w:val="Abstract"/></w:pPr>${wRuns([{ t: para.trim() }])}</w:p>`);
      }
      if (model.blocks.some(b => b.k === 'h2' || b.k === 'h3')) {
        body.push('<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:r><w:t>Table of Contents</w:t></w:r></w:p>');
        // a contents field Word fills in (with page numbers) when it updates fields; until then it lists the headings
        const heads = model.blocks.filter(b => b.k === 'h2' || b.k === 'h3');
        const begin = '<w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\o "1-2" \\h \\z \\u </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>';
        heads.forEach((b, k) => body.push(`<w:p><w:pPr><w:pStyle w:val="${b.k === 'h2' ? 'TOC1' : 'TOC2'}"/></w:pPr>${k ? '' : begin}${wRuns(b.runs.filter(r => r.ref == null).map(r => ({ t: r.t })))}${k === heads.length - 1 ? '<w:r><w:fldChar w:fldCharType="end"/></w:r>' : ''}</w:p>`));
      }
      body.push('<w:p><w:r><w:br w:type="page"/></w:r></w:p>');
    }
    if (o.title) body.push(`<w:p><w:pPr><w:pStyle w:val="Title"/></w:pPr>${wRuns([{ t: o.title.toUpperCase().replace(/ V\. /g, ' v. ') }])}</w:p>`);
    for (const b of model.blocks) {
      const runs = b.runs.slice();
      if (runs[0] && runs[0].t) runs[0] = Object.assign({}, runs[0], { t: runs[0].t.replace(/^[\t ]+/, '') });
      const ind = (b.ind || 0) * 720;
      if (b.k === 'h2' || b.k === 'h3') body.push(`<w:p><w:pPr><w:pStyle w:val="${b.k === 'h2' ? 'Heading1' : 'Heading2'}"/>${ind ? `<w:ind w:left="${ind}"/>` : ''}</w:pPr>${wRuns(runs)}</w:p>`);
      else if (b.k === 'quote') body.push(`<w:p><w:pPr><w:pStyle w:val="Quote"/>${ind ? `<w:ind w:left="${720 + ind}" w:right="720"/>` : ''}</w:pPr>${wRuns(runs)}</w:p>`);
      else if (b.k === 'li') body.push(`<w:p><w:pPr><w:ind w:left="${1080 + ind}" w:hanging="360"/>${b.align ? `<w:jc w:val="${JC[b.align] || 'left'}"/>` : ''}</w:pPr><w:r><w:t xml:space="preserve">${x(b.mark)}</w:t></w:r><w:r><w:tab/></w:r>${wRuns(runs)}</w:p>`);
      else {
        const plain = b.align && b.align !== 'justify';
        const indA = (ind ? ` w:left="${ind}"` : '') + (plain ? ' w:firstLine="0"' : '');
        body.push(`<w:p><w:pPr>${indA ? `<w:ind${indA}/>` : ''}${plain ? `<w:jc w:val="${JC[b.align] || 'both'}"/>` : ''}</w:pPr>${wRuns(runs)}</w:p>`);
      }
    }
    const sect = `<w:sectPr><w:footerReference w:type="default" r:id="rIdFooter"/><w:footnotePr><w:numFmt w:val="decimal"/></w:footnotePr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/>${o.cover ? '<w:pgNumType w:start="0"/><w:titlePg/>' : ''}</w:sectPr>`;
    const NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"';
    const document = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document ${NS}><w:body>${body.join('')}${sect}</w:body></w:document>`;
    const fn = Object.entries(model.notes).map(([n, runs]) => `<w:footnote w:id="${n}"><w:p><w:pPr><w:pStyle w:val="FootnoteText"/></w:pPr><w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteRef/></w:r><w:r><w:t xml:space="preserve"> </w:t></w:r>${wRuns(runs)}</w:p></w:footnote>`);
    if (star) fn.unshift(`<w:footnote w:id="1"><w:p><w:pPr><w:pStyle w:val="FootnoteText"/></w:pPr><w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:t>*</w:t></w:r><w:r><w:t xml:space="preserve"> ${x(o.authorNote)}</w:t></w:r></w:p></w:footnote>`);
    const footnotes = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:footnotes ${NS}><w:footnote w:type="separator" w:id="-1"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr><w:r><w:separator/></w:r></w:p></w:footnote><w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>${fn.join('')}</w:footnotes>`;
    const rpr = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman"/>';
    const styles = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles ${NS}><w:docDefaults><w:rPrDefault><w:rPr>${rpr}<w:sz w:val="24"/><w:szCs w:val="24"/><w:lang w:val="en-US"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="480" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/><w:pPr><w:ind w:firstLine="720"/><w:jc w:val="both"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:ind w:firstLine="0"/><w:jc w:val="center"/><w:spacing w:after="240"/></w:pPr><w:rPr><w:b/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:ind w:firstLine="0"/><w:jc w:val="center"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:ind w:firstLine="0"/><w:jc w:val="left"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:i/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Quote"><w:name w:val="Quote"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="240" w:line="240" w:lineRule="auto"/><w:ind w:left="720" w:right="720" w:firstLine="0"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="Abstract"><w:name w:val="Abstract"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="120" w:line="240" w:lineRule="auto"/><w:ind w:firstLine="0"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="FootnoteText"><w:name w:val="footnote text"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="40" w:line="240" w:lineRule="auto"/><w:ind w:firstLine="360"/><w:jc w:val="both"/></w:pPr><w:rPr><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr></w:style>
<w:style w:type="character" w:styleId="FootnoteReference"><w:name w:val="footnote reference"/><w:rPr><w:vertAlign w:val="superscript"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Footer"><w:name w:val="footer"/><w:basedOn w:val="Normal"/><w:pPr><w:ind w:firstLine="0"/><w:jc w:val="right"/><w:spacing w:line="240" w:lineRule="auto"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="TOC1"><w:name w:val="toc 1"/><w:basedOn w:val="Normal"/><w:pPr><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9350"/></w:tabs><w:spacing w:line="240" w:lineRule="auto" w:after="80"/><w:ind w:firstLine="0"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="TOC2"><w:name w:val="toc 2"/><w:basedOn w:val="Normal"/><w:pPr><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9350"/></w:tabs><w:spacing w:line="240" w:lineRule="auto" w:after="80"/><w:ind w:left="360" w:firstLine="0"/></w:pPr></w:style>
</w:styles>`;
    const footer = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:ftr ${NS}><w:p><w:pPr><w:pStyle w:val="Footer"/></w:pPr><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>`;
    const settings = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:settings ${NS}><w:defaultTabStop w:val="720"/>${o.cover ? '<w:updateFields w:val="true"/>' : ''}<w:footnotePr><w:footnote w:id="-1"/><w:footnote w:id="0"/></w:footnotePr><w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat></w:settings>`;
    const ctypes = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/><Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>`;
    const rels = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>`;
    const drels = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rIdSettings" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/><Relationship Id="rIdNotes" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes" Target="footnotes.xml"/><Relationship Id="rIdFooter" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>`;
    const core = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>${x(o.title || 'Untitled')}</dc:title>${!o.anon && o.author ? `<dc:creator>${x(o.author)}</dc:creator>` : '<dc:creator></dc:creator>'}<cp:lastModifiedBy></cp:lastModifiedBy></cp:coreProperties>`;
    return [['[Content_Types].xml', ctypes], ['_rels/.rels', rels], ['word/document.xml', document], ['word/_rels/document.xml.rels', drels],
      ['word/styles.xml', styles], ['word/settings.xml', settings], ['word/footnotes.xml', footnotes], ['word/footer1.xml', footer], ['docProps/core.xml', core]];
  }
  // a zip with stored (uncompressed) entries
  const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
  const crc32 = b => { let c = 0xFFFFFFFF; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 0xFF] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; };
  function zip(files) {
    const enc = new TextEncoder(), parts = [], central = [];
    let off = 0;
    const d = new Date(), time = (d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1), date = ((d.getFullYear() - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate();
    for (const [name, text] of files) {
      const nb = enc.encode(name), data = typeof text === 'string' ? enc.encode(text) : text, crc = crc32(data);
      const h = new DataView(new ArrayBuffer(30));
      h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true); h.setUint16(8, 0, true);
      h.setUint16(10, time, true); h.setUint16(12, date, true); h.setUint32(14, crc, true); h.setUint32(18, data.length, true); h.setUint32(22, data.length, true);
      h.setUint16(26, nb.length, true); h.setUint16(28, 0, true);
      parts.push(new Uint8Array(h.buffer), nb, data);
      const c = new DataView(new ArrayBuffer(46));
      c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true); c.setUint16(10, 0, true);
      c.setUint16(12, time, true); c.setUint16(14, date, true); c.setUint32(16, crc, true); c.setUint32(20, data.length, true); c.setUint32(24, data.length, true);
      c.setUint16(28, nb.length, true); c.setUint32(42, off, true);
      central.push(new Uint8Array(c.buffer), nb);
      off += 30 + nb.length + data.length;
    }
    const csize = central.reduce((s, b) => s + b.length, 0);
    const e = new DataView(new ArrayBuffer(22));
    e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, csize, true); e.setUint32(16, off, true);
    const all = [...parts, ...central, new Uint8Array(e.buffer)], out = new Uint8Array(all.reduce((s, b) => s + b.length, 0));
    let p = 0; for (const b of all) { out.set(b, p); p += b.length; }
    return out;
  }
  const docx = (model, o) => zip(docxParts(model, o));

  /* ------------------------------------------------------------ the view */
  const V = () => window.LC_VER || '';
  let libP = null;
  const pdfLib = () => libP || (libP = window.LexCore.loadScriptOnce('vendor/pdf-lib/pdf-lib.min.js').then(() => window.PDFLib).catch(e => { libP = null; throw e; }));
  let pdfjsP = null;
  const pdfjs = () => pdfjsP || (pdfjsP = import(window.lcUrl(`./vendor/pdfjs/pdf.min.js`)).then(m => { m.GlobalWorkerOptions.workerSrc = window.lcUrl(`vendor/pdfjs/pdf.worker.min.js`); return m; }).catch(e => { pdfjsP = null; throw e; }));
  const fileName = (t, ext) => (String(t || 'draft').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60) || 'draft') + '.' + ext;
  function download(bytes, name, type) {
    const a = document.createElement('a'), u = URL.createObjectURL(new Blob([bytes], { type }));
    a.href = u; a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(u), 4000);
  }
  function mount(L) {
    const el = document.createElement('div');
    el.className = 'wr-exp';
    L.addView('export', 'Export', el);
    const st = L.st;
    st.exp = Object.assign({ cover: true, anon: true, author: '', authorNote: '', abstract: '' }, st.exp || {});
    el.innerHTML = `<section class="wr-opts" aria-label="Export settings">
        <h2>Export</h2>
        <div class="wr-fmt"><b>Law review Note manuscript</b>Times 12 pt, double-spaced · footnotes 10 pt, single-spaced, at the foot of each page · 1-inch margins · page numbers bottom right · Bluebook citations</div>
        <label class="wr-chk"><input type="checkbox" name="cover"${st.exp.cover ? ' checked' : ''}><span>Cover page with the abstract and a table of contents</span></label>
        <label class="wr-chk"><input type="checkbox" name="anon"${st.exp.anon ? ' checked' : ''}><span>Leave my name off for anonymous review</span></label>
        <label class="wr-fld" data-who>Your name<input name="author" value="${esc(st.exp.author)}" autocomplete="name"></label>
        <label class="wr-fld" data-who>Note on your name <small>(school, class year, thanks)</small><input name="authorNote" value="${esc(st.exp.authorNote)}"></label>
        <label class="wr-fld">Abstract <small>about 250 words</small><textarea name="abstract" rows="6">${esc(st.exp.abstract)}</textarea></label>
        <p class="wr-muted" id="wr-exp-wc"></p>
        <p class="wr-wbox" id="wr-exp-warn" hidden></p>
        <div class="wr-acts"><button type="button" class="btn btn-primary" data-dl="pdf">Download PDF</button><button type="button" class="btn btn-ghost" data-dl="docx">Download Word</button></div>
        <p class="wr-muted">The PDF uses the standard Times font that PDF readers carry. The Word file has real footnotes, so Word places them as you edit; its table of contents fills in when Word asks to update fields.</p>
      </section>
      <div class="wr-sheets" id="wr-sheets" aria-label="Page preview"><p class="wr-muted">Preparing the preview…</p></div>`;
    const form = el.querySelector('.wr-opts');
    const opts = () => ({ cover: st.exp.cover, anon: st.exp.anon, author: st.exp.author.trim(), authorNote: st.exp.authorNote.trim(), abstract: st.exp.abstract.trim(), title: L.app.querySelector('#wr-title').value.trim() || 'Untitled' });
    const sync = () => { el.querySelectorAll('[data-who]').forEach(x => { x.hidden = st.exp.anon; }); };
    form.addEventListener('input', e => {
      const t = e.target; if (!t.name) return;
      st.exp[t.name] = t.type === 'checkbox' ? t.checked : t.value;
      sync(); L.schedule(); clearTimeout(mount.t); mount.t = setTimeout(preview, 600);
    });
    sync();
    const model = () => fromDom(L.ed, L.noteText, L.order());
    let tok = 0;
    async function preview() {
      const my = ++tok, box = el.querySelector('#wr-sheets');
      L.drawCites();
      const m = model(), warn = el.querySelector('#wr-exp-warn');
      const blanks = L.notesEl.querySelectorAll('span.wc.warn').length;
      warn.hidden = !blanks;
      warn.textContent = blanks ? `${blanks} citation${blanks === 1 ? ' has' : 's have'} a blank first page. The Check view lists ${blanks === 1 ? 'it' : 'them'}.` : '';
      const words = s => (String(s).match(/[A-Za-z0-9’'§.-]+/g) || []).length;
      const bw = m.blocks.reduce((n, b) => n + words(plainOf(b.runs)), 0), nw = Object.values(m.notes).reduce((n, r) => n + words(plainOf(r)), 0);
      el.querySelector('#wr-exp-wc').textContent = `${bw.toLocaleString()} words without footnotes, ${(bw + nw).toLocaleString()} with them.`;
      try {
        await pdfLib();
        const out = await pdf(m, opts());
        if (my !== tok) return;
        const lib = await pdfjs();
        const d = await lib.getDocument({ data: out.bytes.slice() }).promise;
        if (my !== tok) return;
        box.innerHTML = '';
        const w = Math.min(560, box.clientWidth - 48 || 560);
        for (let i = 1; i <= d.numPages; i++) {
          const pg = await d.getPage(i), vp = pg.getViewport({ scale: w / 612 * (window.devicePixelRatio || 1) });
          const c = document.createElement('canvas'); c.width = vp.width; c.height = vp.height; c.className = 'wr-sheet';
          c.style.width = w + 'px'; c.setAttribute('role', 'img'); c.setAttribute('aria-label', `Page ${i} of ${d.numPages}`);
          box.appendChild(c);
          await pg.render({ canvasContext: c.getContext('2d'), viewport: vp }).promise;
          if (my !== tok) return;
        }
      } catch (e) {
        if (my === tok) box.innerHTML = `<p class="wr-muted">The preview could not be drawn (${esc(e.message)}). The downloads may still work.</p>`;
      }
    }
    el.querySelectorAll('[data-dl]').forEach(b => b.onclick = async () => {
      const o = opts();
      try {
        if (b.dataset.dl === 'pdf') { await pdfLib(); L.drawCites(); const out = await pdf(model(), o); download(out.bytes, fileName(o.title, 'pdf'), 'application/pdf'); }
        else download(docx(model(), o), fileName(o.title, 'docx'), 'application/vnd.openxmlformats-officedocument.wordprocessingml.document');
      } catch (e) { L.toast('The file could not be made: ' + e.message); }
    });
    L.onShow.export = preview;
  }
  window.LexWriterExport = { _test: { fromDom, layout, words, breakLines, winAnsi, docxParts, zip, crc32, pdf, PAGE } };
  if (window.LexWriter) window.LexWriter.extend(mount);
})();
