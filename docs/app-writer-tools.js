/* Working tools of the article writer (window.LexWriterTools; app-writer.js loads it).
   - Outline (pane tab): the draft's headings with the words in each part, and notes to yourself typed as [[like this]].
   - Find and replace, in the text and the footnotes.
   - Versions: up to 8 copies of the draft in this browser (cl-draftv:<id>), one kept by itself every 20 minutes of writing.
   - Find support: the cases later courts cite for a point like the sentence at the cursor, then the opinion sentences closest to it,
     from the decisions the research index ranks for it.
   - Authorities (view): every source the draft cites, by kind, with its footnotes; copied as text or formatted.
   - Closest articles (in the Authorities view): articles on the site nearest to the draft's title, headings and vocabulary.
   - Word import (the drafts page): a .docx with its headings, lists, quotations, italics and footnotes.
   Pure helpers are exported as _test. */
(function () {
  'use strict';
  if (window.LexWriterTools) return;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n).toLocaleString('en-US');
  const words = s => (String(s).match(/[A-Za-z0-9’'§.-]+/g) || []).length;
  const VK = 'cl-draftv:', MAX = 8, EVERY = 20 * 60 * 1000;

  /* ------------------------------------------------------------ versions */
  const versions = id => { try { const v = JSON.parse(localStorage.getItem(VK + id)); return Array.isArray(v) ? v.filter(x => x && x.d && x.t) : []; } catch (e) { return []; } };
  // newest first; when the browser's storage is full the oldest copies go first
  function keepVersion(d, name) {
    const list = versions(d.id), copy = JSON.parse(JSON.stringify({ title: d.title, html: d.html, fns: d.fns, cites: d.cites, src: d.src, n: d.n, w: d.w || 0, f: d.f || 0 }));
    if (list[0] && list[0].d.html === copy.html && JSON.stringify(list[0].d.fns) === JSON.stringify(copy.fns) && JSON.stringify(list[0].d.cites) === JSON.stringify(copy.cites)) return list[0];
    list.unshift({ t: Date.now(), name: name || '', d: copy });
    list.length = Math.min(list.length, MAX);
    while (list.length) { try { localStorage.setItem(VK + d.id, JSON.stringify(list)); return list[0]; } catch (e) { list.pop(); } }
    return null;
  }

  /* ------------------------------------------------------------ find and replace */
  // the text nodes under root as one string; footnote markers and citations break it, so a match never runs across one
  function textMap(root) {
    const segs = []; let text = '';
    (function walk(n) {
      for (const c of n.childNodes) {
        if (c.nodeType === 3) { segs.push({ n: c, at: text.length }); text += c.data; }
        else if (c.nodeType === 1) {
          if (c.matches('sup.fn, span.wc, br')) { text += '\uFFFC'; continue; }
          walk(c);
          if (/^(P|LI|H2|H3|BLOCKQUOTE|DIV)$/.test(c.tagName)) text += '\uFFFC';
        }
      }
    })(root);
    return { text, segs };
  }
  // quotes and apostrophes match in either form
  const pattern = (q, o) => { const p = q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/["“”]/g, '["“”]').replace(/['‘’]/g, "['‘’]"); return new RegExp(o && o.whole ? `(?<![\\p{L}\\p{N}])${p}(?![\\p{L}\\p{N}])` : p, o && o.cs ? 'gu' : 'giu'); };
  const locate = (text, q, o) => q ? [...text.matchAll(pattern(q, o))].map(m => [m.index, m.index + m[0].length]) : [];
  function nodeAt(map, pos, end) { let hit = null; for (const s of map.segs) { if (s.at < pos || (!end && s.at === pos)) { if (pos <= s.at + s.n.data.length && (end || pos < s.at + s.n.data.length || !s.n.data.length)) hit = s; } } return hit && { n: hit.n, o: pos - hit.at }; }
  function rangeOf(map, a, b) { const s = nodeAt(map, a), e = nodeAt(map, b, true); if (!s || !e) return null; const r = document.createRange(); r.setStart(s.n, s.o); r.setEnd(e.n, e.o); return r; }

  /* ------------------------------------------------------------ outline */
  function outline(ed) {
    const out = []; let cur = { k: '', t: 'Before the first heading', w: 0, el: null };
    for (const b of ed.children) {
      if (/^H[23]$/.test(b.tagName)) { if (cur.el || cur.w) out.push(cur); cur = { k: b.tagName, t: plain(b) || 'Untitled heading', w: 0, el: b }; } else cur.w += words(plain(b));
    }
    if (cur.el || cur.w) out.push(cur);
    return out;
  }
  function plain(el) { const c = el.cloneNode(true); c.querySelectorAll('sup.fn').forEach(s => s.remove()); return (c.textContent || '').replace(/[\u200B]/g, '').replace(/\s+/g, ' ').trim(); }
  const selfNotes = text => [...String(text).matchAll(/\[\[([^\[\]]{1,400})\]\]/g)].map(m => m[1].trim());

  /* ------------------------------------------------------------ find support */
  const STOP = new Set('the and that this with from have has had was were are not but for its their there which would could should shall will been being into upon such than then them they what when where who whom whose other only also more most some any all under over between because about after before does did done may might must can cannot one two very own same court courts case cases'.split(' '));
  const stem = w => w.length > 5 ? w.replace(/(?:ations?|ing|ies|ed|es|s|ly)$/, '') : w.replace(/s$/, '');
  const bag = s => new Set((String(s).toLowerCase().match(/[a-z][a-z'’-]{2,}/g) || []).filter(w => !STOP.has(w)).map(w => stem(w.replace(/['’]s$/, ''))));
  // rank: [{t, ...}] sentences against the draft's; words that few of the sentences hold count for more
  function rank(target, list) {
    const T = [...bag(target)], df = new Map(), bags = list.map(s => bag(s.t));
    for (const b of bags) for (const w of T) if (b.has(w)) df.set(w, (df.get(w) || 0) + 1);
    const wt = w => Math.log(1 + list.length / (1 + (df.get(w) || 0))), total = T.reduce((n, w) => n + wt(w), 0) || 1;
    return list.map((s, i) => { let v = 0, n = 0; for (const w of T) if (bags[i].has(w)) { v += wt(w); n++; } return Object.assign({}, s, { v: v / total / (1 + Math.max(0, bags[i].size - 40) / 80) * (s.k === 'majority' ? 1.1 : 1), n }); })
      .filter(s => s.n >= Math.min(3, T.length)).sort((a, b) => b.v - a.v).filter((s, i, l) => s.v >= l[0].v * 0.5);
  }
  // the sentence of a paragraph that holds position p: {t, a, b}, with a and b where it starts and ends in the text
  function sentenceAt(text, p) {
    const cuts = [0]; const re = /[.?!][”"’)]*\uFFFC*\s+(?=[“"(\[A-Z])/g; let m;
    while ((m = re.exec(text))) { if (!/(?:\b[A-Z]|\bv|\bU\.S|\bNo|\bInc|\bCo|\bDr|\bMr|\bMs|\bCir|\bCt)\.$/.test(text.slice(0, m.index + 1))) cuts.push(m.index + m[0].length); }
    cuts.push(text.length);
    for (let i = 0; i + 1 < cuts.length; i++) if (p < cuts[i + 1] || i + 2 === cuts.length) { const raw = text.slice(cuts[i], cuts[i + 1]).replace(/[\s\uFFFC\u200B]+$/, ''); return { t: raw.replace(/[\uFFFC\u200B]/g, '').trim(), a: cuts[i], b: cuts[i] + raw.length }; }
    return { t: '', a: 0, b: 0 };
  }

  /* ------------------------------------------------------------ authorities */
  const GROUPS = [['Cases', x => x.k === 'c'], ['Constitutional provisions', x => x.k === 'u'], ['Statutes', x => x.k === 's'], ['Regulations', x => x.k === 'r'], ['Articles', x => x.k === 'a'], ['Books', x => x.k === 'b'], ['Web pages', x => x.k === 'w'], ['Other sources', x => x.k === 'o']];
  const sortKey = (x, t) => x.k === 's' && x.cl ? `${x.rl ? 'r' : 's'} ${x.cl} ${String(x.vol || '').padStart(4, '0')} ${(x.at + x.s).replace(/\d+/g, d => d.padStart(7, '0'))}` : x.k === 's' || x.k === 'r' ? `${String(parseInt(x.tt, 10)).padStart(3, '0')} ${x.s.replace(/\d+/g, d => d.padStart(7, '0'))}` : x.k === 'u' ? x.st ? '3' + x.bb + x.id.replace(/\d+/g, d => d.padStart(4, '0')) : (/^art/.test(x.loc) ? '1' : /^am/.test(x.loc) ? '2' : '0') + x.id.replace(/\d+/g, d => d.padStart(2, '0'))
    : x.k === 'a' || x.k === 'b' || x.k === 'w' ? ((x.au || [])[0] || '').replace(/,?\s+(Jr\.|Sr\.|II|III|IV)$/, '').split(' ').pop().toLowerCase() + ' ' + t.toLowerCase() : t.toLowerCase().replace(/^(?:in re|ex parte|the) /, '');
  // cites in footnote order [{s, fn}] and the source records -> [[heading, [{x, runs, t, n: [footnotes]}]]]
  function authorities(cites, src) {
    const by = new Map();
    for (const c of cites) if (src[c.s]) { if (!by.has(c.s)) by.set(c.s, new Set()); by.get(c.s).add(c.fn); }
    const W = window.LexWriterCite, all = [...by].map(([s, n]) => { const x = src[s], runs = W.runs(x); return { s, x, runs, t: W.text(runs), n: [...n].sort((a, b) => a - b) }; });
    return GROUPS.map(([h, is]) => [h, all.filter(a => is(a.x)).sort((a, b) => sortKey(a.x, a.t) < sortKey(b.x, b.t) ? -1 : 1)]).filter(g => g[1].length);
  }

  /* ------------------------------------------------------------ Word import */
  async function unzip(buf) {
    const u = new Uint8Array(buf), v = new DataView(u.buffer, u.byteOffset, u.byteLength), out = {};
    let e = -1;
    for (let i = u.length - 22; i >= Math.max(0, u.length - 66000); i--) if (v.getUint32(i, true) === 0x06054b50) { e = i; break; }
    if (e < 0) throw new Error('This is not a Word (.docx) file.');
    let p = v.getUint32(e + 16, true);
    const n = v.getUint16(e + 10, true), dec = new TextDecoder();
    for (let i = 0; i < n && v.getUint32(p, true) === 0x02014b50; i++) {
      const method = v.getUint16(p + 10, true), size = v.getUint32(p + 20, true), nl = v.getUint16(p + 28, true), xl = v.getUint16(p + 30, true), cl = v.getUint16(p + 32, true), at = v.getUint32(p + 42, true);
      const name = dec.decode(u.subarray(p + 46, p + 46 + nl));
      p += 46 + nl + xl + cl;
      if (!/^word\/(document|footnotes|endnotes|styles|numbering)\.xml$/.test(name)) continue;
      const s = at + 30 + v.getUint16(at + 26, true) + v.getUint16(at + 28, true), raw = u.subarray(s, s + size);
      if (method === 0) out[name] = dec.decode(raw);
      else if (method === 8) out[name] = await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text();
    }
    if (!out['word/document.xml']) throw new Error('This is not a Word (.docx) file.');
    return out;
  }
  const kids = (n, name) => [...n.childNodes].filter(c => c.localName === name);
  const kid = (n, name) => n && [...n.childNodes].find(c => c.localName === name) || null;
  const val = n => n ? n.getAttributeNS('http://schemas.openxmlformats.org/wordprocessingml/2006/main', 'val') || n.getAttribute('w:val') || '' : '';
  // files: the unzipped parts -> {title, html, fns: {f1: {h}}, n: next id, notes: how many}
  function fromWord(files) {
    const parse = s => new DOMParser().parseFromString(s || '<x/>', 'application/xml');
    const style = {};
    for (const s of parse(files['word/styles.xml']).getElementsByTagNameNS('*', 'style')) {
      const id = s.getAttribute('w:styleId') || '', name = val(kid(s, 'name')).toLowerCase(), lvl = val(kid(kid(s, 'pPr') || s, 'outlineLvl'));
      style[id] = /^title$/.test(name) ? 'title' : /^heading 1$/.test(name) || lvl === '0' ? 'h2' : /^heading [2-9]$/.test(name) || (lvl && +lvl < 9) ? 'h3' : /quot|block text|extract/.test(name) ? 'blockquote' : '';
    }
    const num = {};   // numbering id -> bullets or numbers
    { const N = parse(files['word/numbering.xml']), abs = {};
      for (const a of N.getElementsByTagNameNS('*', 'abstractNum')) { const l = kid(a, 'lvl'); abs[a.getAttribute('w:abstractNumId')] = val(kid(l, 'numFmt')) === 'bullet' ? 'ul' : 'ol'; }
      for (const a of N.getElementsByTagNameNS('*', 'num')) num[a.getAttribute('w:numId')] = abs[val(kid(a, 'abstractNumId'))] || 'ol'; }
    const fns = {}, noteOf = {}, order = [];
    const on = (rp, name) => { const e = kid(rp, name); return !!e && !/^(0|false|none|off)$/.test(val(e)); };
    function runs(p, note) {
      let h = '';
      (function walk(n) {
        for (const c of n.childNodes) {
          const k = c.localName;
          if (k === 'del' || k === 'moveFrom' || k === 'pPr' || k === 'rPr') continue;
          if (k !== 'r') { if (c.nodeType === 1) walk(c); continue; }
          let t = '';
          for (const x of c.childNodes) {
            if (x.localName === 't') t += esc(x.textContent);
            else if (x.localName === 'tab') t += '\t';
            else if (x.localName === 'br' || x.localName === 'cr') t += x.getAttribute && x.getAttribute('w:type') === 'page' ? '' : '<br>';
            else if (x.localName === 'noBreakHyphen') t += '-';
            else if (!note && (x.localName === 'footnoteReference' || x.localName === 'endnoteReference')) {
              const key = x.localName[0] + x.getAttribute('w:id'), id = 'f' + (order.length + 1).toString(36);
              noteOf[id] = key; order.push(id); t += `<sup class="fn" data-id="${id}">${order.length}</sup>`;
            }
          }
          if (!t) continue;
          const rp = kid(c, 'rPr'), b = on(rp, 'b'), i = on(rp, 'i'), u = on(rp, 'u');
          h += (b ? '<b>' : '') + (i ? '<i>' : '') + (u ? '<u>' : '') + t + (u ? '</u>' : '') + (i ? '</i>' : '') + (b ? '</b>' : '');
        }
      })(p);
      return h.replace(/<\/i><i>|<\/b><b>|<\/u><u>/g, '');
    }
    let html = '', list = '', title = '';
    const close = () => { if (list) { html += `</${list}>`; list = ''; } };
    const body = parse(files['word/document.xml']).getElementsByTagNameNS('*', 'body')[0];
    if (!body) throw new Error('The Word file has no text.');
    for (const p of body.getElementsByTagNameNS('*', 'p')) {
      const pp = kid(p, 'pPr'), st = style[val(kid(pp, 'pStyle'))] || '', h = runs(p, false), bare = h.replace(/<[^>]+>/g, '').trim();
      if (/^TOC/i.test(val(kid(pp, 'pStyle')))) continue;
      if (st === 'title' && !title && bare) { title = p.textContent.replace(/\s+/g, ' ').trim(); continue; }
      const np = kid(pp, 'numPr'), kind = np && !/^h/.test(st) ? num[val(kid(np, 'numId'))] || 'ol' : '';
      if (kind) { if (list !== kind) { close(); html += `<${kind}>`; list = kind; } if (h) html += `<li>${h}</li>`; continue; }
      close();
      if (!bare && !/<sup/.test(h)) continue;
      const tag = /^(h2|h3|blockquote)$/.test(st) ? st : 'p', jc = val(kid(pp, 'jc'));
      html += `<${tag}${tag === 'p' && jc === 'center' ? ' style="text-align: center"' : ''}>${tag[0] === 'h' ? h.replace(/<\/?[bi]>/g, '') : h}</${tag}>`;
    }
    close();
    const notes = {};
    for (const [part, pre, name] of [['word/footnotes.xml', 'f', 'footnote'], ['word/endnotes.xml', 'e', 'endnote']]) for (const f of parse(files[part]).getElementsByTagNameNS('*', name)) {
      notes[pre + f.getAttribute('w:id')] = [...f.getElementsByTagNameNS('*', 'p')].map(p => runs(p, true)).join('<br>').replace(/^(?:\s|<br>)+/, '');
    }
    for (const id of order) fns[id] = { h: notes[noteOf[id]] || '' };
    return { title, html: html || '<p><br></p>', fns, n: order.length + 1, notes: order.length };
  }
  async function importFile(file) {
    if (!/\.docx$/i.test(file.name)) throw new Error('Choose a Word file that ends in .docx.');
    if (file.size > 30e6) throw new Error('The file is larger than 30 MB.');
    const r = fromWord(await unzip(await file.arrayBuffer()));
    r.title = r.title || file.name.replace(/\.docx$/i, '').replace(/[-_]+/g, ' ');
    return r;
  }

  /* ------------------------------------------------------------ in the editor */
  function mount(L) {
    const { st, ed, app } = L, core = window.LexCore;

    // --- outline tab, with versions under it
    const pane = document.createElement('div'); pane.className = 'wr-list';
    L.addPane('outline', 'Outline', pane, drawOutline);
    let shown = [];
    function drawOutline() {
      shown = outline(ed);
      const mine = selfNotes(plain(ed) + ' ' + L.notesEl.textContent), vs = versions(st.id);
      const when = t => new Date(t).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
      pane.innerHTML = `<section><h3 class="wr-h">Outline</h3>${shown.some(s => s.el) ? `<ol class="wr-outl">${shown.map((s, i) => `<li class="${s.k === 'H3' ? 'sub' : ''}">${s.el ? `<button type="button" data-o="${i}">${esc(s.t)}</button>` : `<span>${esc(s.t)}</span>`}<small>${fmt(s.w)} words</small></li>`).join('')}</ol>` : '<p class="wr-muted">Give parts of the draft a heading style (Ctrl+Alt+1 or 2) and they are listed here.</p>'}</section>
        <section><h3 class="wr-h">Notes to yourself</h3>${mine.length ? `<ul class="wr-selfn">${mine.map((n, i) => `<li><button type="button" data-sn="${i}">${esc(n)}</button></li>`).join('')}</ul>` : '<p class="wr-muted">Type a note in double brackets, like [[check this date]], and it is listed here and in Check.</p>'}</section>
        <section><h3 class="wr-h">Versions</h3><p class="wr-muted">A copy is kept after every 20 minutes of writing, and whenever you save one. The last ${MAX} stay in this browser.</p>
          <form class="wr-vform"><input aria-label="Name of this version" placeholder="Name (optional)" maxlength="80"><button class="btn btn-ghost btn-sm">Save a version</button></form>
          ${vs.length ? `<ul class="wr-vers">${vs.map((v, i) => `<li><span><b>${esc(v.name || when(v.t))}</b><small>${v.name ? esc(when(v.t)) + ' · ' : ''}${fmt(v.d.w)} words · ${v.d.f} footnote${v.d.f === 1 ? '' : 's'}</small></span><button type="button" class="btn btn-ghost btn-sm" data-rv="${i}">Go back to it</button></li>`).join('')}</ul>` : ''}</section>`;
      pane.querySelectorAll('[data-o]').forEach(b => b.onclick = () => jump(shown[+b.dataset.o].el));
      pane.querySelectorAll('[data-sn]').forEach(b => b.onclick = () => { for (const root of [ed, L.notesEl]) { const m = textMap(root), at = locate(m.text, '[[' + mine[+b.dataset.sn], { cs: true })[0] || null; if (at) { select(m, at); return; } } });
      pane.querySelector('.wr-vform').onsubmit = e => { e.preventDefault(); L.save(); L.toast(keepVersion(st, e.target.querySelector('input').value.trim()) ? 'Version saved.' : 'Could not save a version: this browser’s storage is full.'); drawOutline(); };
      pane.querySelectorAll('[data-rv]').forEach(b => b.onclick = () => {
        const v = versions(st.id)[+b.dataset.rv]; if (!v) return;
        L.save(); keepVersion(st, 'Before going back');
        L.load(v.d); drawOutline(); L.toast('The draft is back at that version. The text you had is saved as “Before going back”.');
      });
    }
    function jump(el) { el.scrollIntoView({ block: 'center', behavior: 'smooth' }); el.classList.add('wr-flash'); setTimeout(() => el.classList.remove('wr-flash'), 1400); }
    let lastV = Date.now();
    L.onSave.push(() => { if (Date.now() - lastV > EVERY && (st.w || 0) > 30) { lastV = Date.now(); keepVersion(st); } });

    // --- find and replace
    const bar = document.createElement('form'); bar.className = 'wr-find'; bar.hidden = true; bar.setAttribute('role', 'search');
    bar.innerHTML = `<input name="q" type="search" aria-label="Find" placeholder="Find" autocomplete="off"><input name="r" aria-label="Replace with" placeholder="Replace with" autocomplete="off">
      <label><input type="checkbox" name="cs"> Match case</label><label><input type="checkbox" name="whole"> Whole words</label><span aria-live="polite"></span>
      <button type="button" class="btn btn-ghost btn-sm" data-d="-1">Previous</button><button type="button" class="btn btn-ghost btn-sm" data-d="1">Next</button><button type="button" class="btn btn-ghost btn-sm" data-one>Replace</button><button type="button" class="btn btn-ghost btn-sm" data-all>Replace all</button><button type="button" class="btn btn-ghost btn-sm" data-x aria-label="Close find and replace">Close</button>`;
    app.querySelector('.wr-tools').after(bar);
    const btn = document.createElement('button'); btn.type = 'button'; btn.className = 'btn wr-tb wr-findb'; btn.textContent = 'Find'; btn.title = 'Find and replace (Ctrl+Shift+H)'; btn.setAttribute('aria-label', 'Find and replace');
    app.querySelector('#wr-undo').before(btn);
    let hits = [], cur = -1;
    const opt = () => ({ cs: bar.cs.checked, whole: bar.whole.checked });
    function scan() {
      hits = [];
      for (const root of [ed, ...L.notesEl.querySelectorAll('.wr-ntext')]) for (const at of locate(textMap(root).text, bar.q.value, opt())) hits.push({ root, at });
      if (cur >= hits.length) cur = hits.length - 1;
      say();
    }
    const say = () => { bar.querySelector('span').textContent = bar.q.value ? hits.length ? `${cur < 0 ? '' : cur + 1 + ' of '}${hits.length}` : 'None' : ''; };
    function select(m, at) { const r = rangeOf(m, at[0], at[1]); if (!r) return; (r.startContainer.parentNode.closest('[contenteditable="true"]') || ed).focus({ preventScroll: true }); const s = getSelection(); s.removeAllRanges(); s.addRange(r); const e = r.startContainer.parentNode; e.scrollIntoView({ block: 'center' }); }
    function go(d) { scan(); if (!hits.length) return; cur = (cur + d + hits.length) % hits.length; const h = hits[cur]; select(textMap(h.root), h.at); say(); }
    // the replacement takes the style of the first letter it replaces
    function put(h) {
      const r = rangeOf(textMap(h.root), h.at[0], h.at[1]); if (!r) return;
      const n = r.startContainer, o = r.startOffset, with_ = bar.r.value;
      if (n === r.endContainer) n.data = n.data.slice(0, o) + with_ + n.data.slice(r.endOffset); else { r.deleteContents(); n.data = n.data.slice(0, o) + with_ + n.data.slice(o); }
    }
    btn.addEventListener('mousedown', e => e.preventDefault());
    btn.onclick = openFind;
    function openFind() { bar.hidden = !bar.hidden; if (!bar.hidden) { const s = String(getSelection()).trim(); if (s && s.length < 80 && !/\n/.test(s)) bar.q.value = s; bar.q.focus(); bar.q.select(); scan(); } }
    app.addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.shiftKey && /^h$/i.test(e.key)) { e.preventDefault(); openFind(); } });
    bar.addEventListener('input', () => { cur = -1; scan(); });
    bar.onsubmit = e => { e.preventDefault(); go(1); };
    bar.querySelectorAll('[data-d]').forEach(b => b.onclick = () => go(+b.dataset.d));
    bar.querySelector('[data-x]').onclick = () => { bar.hidden = true; };
    bar.addEventListener('keydown', e => { if (e.key === 'Escape') { bar.hidden = true; ed.focus({ preventScroll: true }); } });
    const after = () => { L.sync(); L.keepNotes(); L.schedule(); };
    bar.querySelector('[data-one]').onclick = () => { scan(); if (!hits.length) return; if (cur < 0) { go(1); return; } put(hits[cur]); after(); cur -= 1; go(1); };
    bar.querySelector('[data-all]').onclick = () => {
      scan(); if (!hits.length) return;
      L.save(); keepVersion(st, `Before replacing “${bar.q.value.slice(0, 30)}”`);
      const n = hits.length; for (const h of hits.slice().reverse()) put(h);
      after(); cur = -1; scan(); L.toast(`${fmt(n)} replaced. The draft as it was is under Outline › Versions.`);
    };

    // --- find support for the sentence at the cursor
    const sup = document.createElement('button'); sup.type = 'button'; sup.className = 'btn btn-ghost btn-sm wr-supb'; sup.textContent = 'Find support for this sentence';
    sup.title = 'Sentences from Supreme Court opinions closest to the one at your cursor, or to the words you selected';
    // --- doctrines the paragraph at the cursor may raise (the issue spotter, app-issues.js)
    const iss = document.createElement('button'); iss.type = 'button'; iss.className = 'btn btn-ghost btn-sm wr-supb'; iss.textContent = 'Issues this paragraph raises';
    iss.title = 'Constitutional doctrines the paragraph at your cursor, or the words you selected, may raise, with cases to start from';
    const helps = document.createElement('div'); helps.className = 'wr-helps'; helps.append(sup, iss);
    app.querySelector('#wr-where').after(helps);
    iss.addEventListener('mousedown', e => e.preventDefault());
    iss.onclick = async () => {
      const s = getSelection(), my = ++tok, at = s.rangeCount && ed.contains(s.anchorNode) ? s.anchorNode : null;
      const own = at ? String(s).trim() : '', b = at && (at.nodeType === 1 ? at : at.parentNode).closest('p,li,blockquote');
      const q = (words(own) >= 6 ? own : b ? textMap(b).text : '').replace(/\u200B|\[\[[^\]]*\]\]/g, '').trim().slice(0, 4000);
      L.tab('s');
      if (words(q) < 6) { res.innerHTML = '<p class="wr-muted">Click in a paragraph that states facts or a problem first, or select one.</p>'; return; }
      L.quiet();
      const head = `<div class="wr-suph"><b>Issues raised by</b> <q>${esc(q.length > 180 ? q.slice(0, 179) + '…' : q)}</q></div>`;
      res.innerHTML = head + '<p class="wr-muted">Reading the paragraph…</p>';
      let list = null;
      try { await window.LexCore.loadScriptOnce('app-issues.js'); list = await window.LexIssues.spot(q); } catch (e) { /* said below */ }
      if (my !== tok) return;
      if (!list) { res.innerHTML = head + '<p class="wr-muted">This could not load. Check the connection and try again.</p>'; return; }
      found = [];
      const rows = await Promise.all(list.map(x => Promise.all(x.cases.map(c => L.caseRow(c[0]))))); if (my !== tok) return;
      const card = (x, i) => `<article class="wr-card"><div class="wr-kind"><span>${x.why ? 'Raised by your words' : 'Raised in similar cases'}</span></div><a class="wr-rt" href="#/doctrines/${esc(x.id)}" target="_blank" rel="noopener">${esc(x.name)}</a>
        <p class="wr-info">${esc(x.blurb)}</p>${x.why ? `<div class="wr-pas"><p>${x.why}</p></div>` : ''}<ul class="wr-icases">${rows[i].filter(Boolean).map(r => `<li><a href="#/case/${esc(r[0])}" target="_blank" rel="noopener">${esc(r[1])}</a> <button type="button" class="btn btn-ghost btn-sm" data-sr="${found.push({ row: r }) - 1}">Cite</button></li>`).join('')}</ul></article>`;
      res.innerHTML = head + (list.length ? '<p class="wr-muted">A starting list, not an answer: it can miss an issue or name a wrong one.</p>' + list.map(card).join('') : '<p class="wr-muted">No doctrine on the site matches this paragraph closely.</p>');
      res.scrollTop = 0;
    };
    sup.addEventListener('mousedown', e => e.preventDefault());
    const res = app.querySelector('#wr-res');
    let tok = 0, found = [];
    function current() {
      const s = getSelection(); if (!s.rangeCount || !ed.contains(s.anchorNode)) return '';   // sources go in at the end of the sentence
      const t = String(s).replace(/\u200B|\[\[[^\]]*\]\]/g, '').trim(); if (words(t) >= 4) return t;
      const e = s.anchorNode.nodeType === 1 ? s.anchorNode : s.anchorNode.parentNode, b = e.closest('p,li,blockquote'); if (!b) return '';
      const m = textMap(b), at = m.segs.find(x => x.n === s.anchorNode), S = sentenceAt(m.text, at ? at.at + s.anchorOffset : 0), end = nodeAt(m, S.b, true);
      if (end) { const c = document.createRange(); c.setStart(end.n, end.o); c.collapse(true); s.removeAllRanges(); s.addRange(c); }
      return S.t;
    }
    sup.onclick = async () => {
      const q = current(), my = ++tok;
      L.tab('s');
      if (words(q) < 4) { res.innerHTML = '<p class="wr-muted">Click in a sentence of your text first, or select one.</p>'; return; }
      L.quiet();   // drops a search still running
      const head = `<div class="wr-suph"><b>Support for</b> <q>${esc(q.length > 180 ? q.slice(0, 179) + '…' : q)}</q></div>`;
      res.innerHTML = head + '<p class="wr-muted">Reading opinions…</p>';
      let list = [];
      // the cases later courts cite for the point (app-authority.js), above the passages; they show even when the passages fail
      const often = window.LexCore.loadScriptOnce('app-authority.js').then(() => Promise.all([window.LexAuthority.find(q), window.LexCore.loadData('overruled', 'OVERRULED').catch(() => null)]))
        .then(async ([A, O]) => { const fate = window.LexAuthority.fates(O), top = A.list.slice(0, 4), rs = await Promise.all(top.map(g => L.caseRow(g.id))); return top.map((g, i) => ({ g, row: rs[i], fate: fate[g.id] })).filter(x => x.row); }).catch(() => []);
      try {
        const R = await window.LexAsk._search(q), ids = [...new Set((R.res || []).filter(r => r.d.k === 'c').map(r => r.d.r[0]))].slice(0, 10);
        const ops = await Promise.all(ids.map(id => L.opinion(id)));
        const all = []; ops.forEach((d, i) => { if (d) for (const s of L.sentences(d)) if (s.t.length < 700) all.push(Object.assign({ id: ids[i] }, s)); });
        const per = {}; list = rank(q, all).filter(s => (per[s.id] = (per[s.id] || 0) + 1) <= 2).slice(0, 10);
      } catch (e) { if (!(await often).length) { if (my === tok) res.innerHTML = head + '<p class="wr-muted">The search could not load. Check the connection and try again.</p>'; return; } }
      const rows = await Promise.all(list.map(s => L.caseRow(s.id))), cited = await often;
      if (my !== tok) return;
      found = list.map((s, i) => Object.assign(s, { row: rows[i] })).filter(s => s.row);
      const near = found.slice(), lead = cited.length ? `<p class="wr-muted">Cases courts cite for a point like this, in those courts’ words. <a href="${esc(window.LexCore.hashFor('authority', { q }))}" target="_blank" rel="noopener">See more</a></p>` + cited.map(x => `<article class="wr-card"><div class="wr-kind"><span>${x.fate ? esc(x.fate) : 'Cited for this point'}</span></div><a class="wr-rt" href="#/case/${esc(x.g.id)}" target="_blank" rel="noopener">${esc(x.row[1])}</a><div class="wr-meta">${esc([x.row[2], x.row[3]].filter(Boolean).join(' · '))}</div>
          <div class="wr-pas"><p>${esc(x.g.points[0].title)}</p></div><div class="wr-acts"><button type="button" class="btn btn-primary btn-sm" data-sr="${found.push({ row: x.row }) - 1}">Insert citation</button></div></article>`).join('') : '';
      res.innerHTML = head + lead + (near.length ? '<p class="wr-muted">Matched by their words, from the ten most relevant decisions. Read each in context: a close match can cut against you.</p>'
        + near.map((s, i) => `<article class="wr-card"><div class="wr-kind"><span>${esc(L.whoOf(s))}</span></div><a class="wr-rt" href="#/case/${esc(s.id)}?tab=opinion" target="_blank" rel="noopener">${esc(s.row[1])}</a><div class="wr-meta">${esc([s.row[2], s.row[3], s.pg != null ? 'at ' + s.pg : ''].filter(Boolean).join(' · '))}</div>
          <div class="wr-pas"><p>${esc(s.t)}</p></div><div class="wr-acts"><button type="button" class="btn btn-primary btn-sm" data-sc="${i}">Insert citation</button><button type="button" class="btn btn-ghost btn-sm" data-sq="${i}">Insert quote</button></div></article>`).join('')
        : lead ? '' : '<p class="wr-muted">No opinion on the site has a sentence close to this one. Try a sentence with more of the legal terms, or search above.</p>');
      res.scrollTop = 0;
    };
    res.addEventListener('mousedown', e => { if (e.target.closest('[data-sc],[data-sq],[data-sr]')) e.preventDefault(); });
    res.addEventListener('click', async e => {
      const r = e.target.closest('[data-sr]');
      if (r) { L.insert({ cite: { s: L.keep(await L.caseSource(found[+r.dataset.sr].row)), sig: 'See' } }); return; }
      const b = e.target.closest('[data-sc],[data-sq]'); if (!b) return;
      const s = found[+(b.dataset.sc || b.dataset.sq)], key = L.keep(await L.caseSource(s.row));
      const cite = { s: key, pin: L.pinFor(s, 0, s.t.length), paren: window.LexWriterCite.opinionParen(s.a, s.k) };
      L.insert(b.dataset.sq != null ? { quote: L.unwrap(s.t), cite: Object.assign({ sig: '' }, cite) } : { cite: Object.assign({ sig: 'See' }, cite) });
    });

    // --- authorities, and the articles closest to the draft
    const view = document.createElement('div'); view.className = 'wr-check wr-auth';
    L.addView('authorities', 'Authorities', view);
    L.onShow.authorities = () => {
      L.drawCites();
      const G = authorities(L.citeOrder(), st.src), H = window.LexWriterCite.html, n = G.reduce((a, g) => a + g[1].length, 0);
      const line = a => `${H(a.runs)}<span class="n"> ${a.n.length > 1 ? 'nn.' : 'n.'} ${a.n.join(', ')}</span>`;
      view.innerHTML = `<div class="wr-ck"><div class="wr-authh"><p>${n ? `${n} source${n === 1 ? '' : 's'} cited.` : 'Nothing cited yet.'}</p>${n ? '<button type="button" class="btn btn-ghost btn-sm" data-cp>Copy the table</button>' : ''}</div>
        <div id="wr-toa">${G.map(([h, l]) => `<h2>${h}</h2><ul class="wr-toa">${l.map(a => `<li>${line(a)}</li>`).join('')}</ul>`).join('')}</div>
        <section><h2>Articles closest to this draft</h2><p class="wr-muted">Articles on this site nearest to your title, headings and the words you use most. Read them before you say the topic is new.</p><button type="button" class="btn btn-ghost btn-sm" data-near>Find them</button><div id="wr-near"></div></section></div>`;
      const cp = view.querySelector('[data-cp]');
      if (cp) cp.onclick = () => window.LexCite.copy({ text: G.map(([h, l]) => h + '\n' + l.map(a => `${a.t}  ${a.n.length > 1 ? 'nn.' : 'n.'} ${a.n.join(', ')}`).join('\n')).join('\n\n'), html: G.map(([h, l]) => `<h3>${h}</h3>` + l.map(a => `<p>${H(a.runs).replace(/<span class="sc">/g, '<span style="font-variant:small-caps">')}, ${a.n.length > 1 ? 'nn.' : 'n.'} ${a.n.join(', ')}</p>`).join('')).join('') }).then(ok => L.toast(ok ? 'Copied.' : 'The browser would not copy. Select the table and copy it.'));
      view.querySelector('[data-near]').onclick = near;
    };
    async function near() {
      const box = view.querySelector('#wr-near'), title = app.querySelector('#wr-title').value.trim(), heads = outline(ed).filter(s => s.el).map(s => s.t).join(' ');
      const count = new Map(); for (const w of (plain(ed).toLowerCase().match(/[a-z]{5,}/g) || [])) if (!STOP.has(w)) count.set(w, (count.get(w) || 0) + 1);
      const top = [...count].filter(([, c]) => c > 1).sort((a, b) => b[1] - a[1]).slice(0, 10).map(x => x[0]).join(' ');
      const q = [/^untitled draft$/i.test(title) ? '' : title, heads, top].join(' ').trim();
      if (words(q) < 3) { box.innerHTML = '<p class="wr-muted">Give the draft a title or some text first.</p>'; return; }
      box.innerHTML = '<p class="wr-muted">Searching…</p>';
      try {
        const R = await window.LexAsk._search(q + (title ? ' ' + title : '')), ids = (R.res || []).filter(r => r.d.k === 'a').map(r => r.d.r[0]).slice(0, 12), recs = (await Promise.all(ids.map(L.articleRecord))).filter(Boolean);
        box.innerHTML = recs.length ? `<ul class="wr-ck-list">${recs.map(a => { const x = L.articleSource(a); return `<li><div class="t"><a href="#/article/${encodeURIComponent(a.id)}" target="_blank" rel="noopener">${esc(a.t)}</a></div><div class="m">${esc([window.LexWriterCite.authorList(a.a), [x.v, x.jn, x.fp].filter(Boolean).join(' '), x.y].filter(Boolean).join(' · '))}${st.src['a:' + a.id] ? ' · cited in this draft' : ''}</div>${a.ab ? `<div class="m">${esc(a.ab.length > 320 ? a.ab.slice(0, 319) + '…' : a.ab)}</div>` : ''}</li>`; }).join('')}</ul>` : '<p class="wr-muted">No article on the site is close to this draft.</p>';
      } catch (e) { box.innerHTML = '<p class="wr-muted">The search could not load. Check the connection and try again.</p>'; }
    }
  }
  window.LexWriterTools = { importFile, versions, keepVersion, dropVersions: id => { try { localStorage.removeItem(VK + id); } catch (e) { /* storage blocked */ } }, selfNotes,
    _test: { locate, rank, sentenceAt, selfNotes, authorities, fromWord, unzip } };
  if (window.LexWriter) window.LexWriter.extend(mount);
})();
