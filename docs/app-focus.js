/* Focus mode for every reader (opinions, AI case briefs, the library readers, the U.S. Code and state codes, the Annotated
   Constitution, the PDF viewer): a "Focus" button hides the site's header, footer and side panels and everything on the page
   around the text, and opens a notes panel beside it (below it on phones, behind a Notes button). × in the corner or Esc leaves.
   Nothing is moved: the text stays where it is in the page (so its own scrolling, pop-ups and search keep working) and the
   rest is hidden with a class. Following a link inside the text (next chapter, another opinion) keeps focus on.
   Notes use the library reader's storage (cl-chnotes:<doc>|<ch>, app-annot.js), so they also appear on My notes (#/notes).
   API: LexFocus.button() -> HTML for the button; LexFocus.attach(button, opts) with
     opts = {target, wide (the reader keeps its own layout and width), doc, ch, chLabel, title, author, cite, href(ch) -> hash, hide: selector of parts of the target to hide}.
   The panel's open/closed state is remembered in cl-focus-notes.
   In a side of the side-by-side view (app-split.js: the page is a frame there), focus mode takes the whole screen, not just
   that side: the side fills the window and the browser goes full screen (LexSplit.focusFrame); leaving brings the sides back. */
(function () {
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const BAR = 48;
  // site chrome that sits directly in <body>; pop-ups, the toast and the audio dock stay
  const CHROME = '.topbar, .sitemap, .footer, .np, .code-toc, .code-toc-shade, .oc-btn, .oc-menu, .oc-panel';
  const KEEP = /(^|\s|-)(pop|tip|toast)(\s|-|$)/;
  let st = null;        // the focus session: {o, hidden: [els], anc: [els], ui, y, vars}
  let again = null;     // {doc, t}: focus was on when the reader navigated, so turn it back on for the same text

  // the side-by-side view this page is a side of, if any
  const host = () => { try { return window.self !== window.top && window.top.LexSplit && window.top.LexSplit.focusFrame ? window.top.LexSplit : null; } catch (e) { return null; } };
  // a side is narrow, but in focus mode it fills the window: judge by the window
  const narrow = () => { try { if (host()) return window.top.innerWidth < 900; } catch (e) {} return innerWidth < 900; };
  const pref = () => { try { const v = localStorage.getItem('cl-focus-notes'); return v == null ? !narrow() : v === '1'; } catch (e) { return !narrow(); } };
  function say(msg) {
    const t = document.getElementById('toast'); if (!t) return;
    t.textContent = msg; t.classList.add('show');
    clearTimeout(say._t); say._t = setTimeout(() => t.classList.remove('show'), 2000);
  }

  /* ------------------------------------------------------------------ notes (same records as the library reader's notes) */
  const key = o => 'cl-chnotes:' + o.doc + '|' + o.ch;
  const sanitize = h => (window.LexAnnot && LexAnnot.sanitize ? LexAnnot.sanitize(h) : String(h || '').replace(/<(?!\/?(p|br|b|strong|i|em|u|ul|ol|li|blockquote|h3|div|span)\b)[^>]*>/gi, ''));
  function readNote(o) { try { const v = JSON.parse(localStorage.getItem(key(o)) || 'null'); return v && v.h ? v.h : ''; } catch (e) { return ''; } }
  function writeNote(o, html) {
    try {
      if (!html) localStorage.removeItem(key(o));
      else localStorage.setItem(key(o), JSON.stringify({ h: html, doc: o.doc, ch: String(o.ch), chLabel: o.chLabel, title: o.title, author: o.author || '', href: o.href(o.ch), at: Date.now() }));
    } catch (e) { return false; }
    if (window.LexAnnot && LexAnnot.updateNotesCount) LexAnnot.updateNotesCount();
    return true;
  }

  /* ------------------------------------------------------------------ the panel and the bar */
  function buildUi(o) {
    const ui = document.createElement('div');
    ui.className = 'lf-ui';
    ui.innerHTML = `<div class="lf-bar" role="toolbar" aria-label="Focus mode">
        <div class="lf-t"><b>${esc(o.title)}</b>${o.chLabel && o.chLabel !== o.title ? `<span>${esc(o.chLabel)}</span>` : ''}</div>
        <button class="lf-nb" aria-pressed="false" title="Show or hide your notes">Notes</button>
        <button class="lf-x" title="Leave focus mode (Esc)" aria-label="Leave focus mode">×</button></div>
      <aside class="lf-notes" aria-label="Your notes" hidden>
        <div class="lf-nh"><span>Notes on <b>${esc(o.chLabel || o.title)}</b></span><a href="#/notes">All my notes</a></div>
        <div class="np-tools lf-tools">
          <button data-cmd="bold" title="Bold (Ctrl+B)"><b>B</b></button><button data-cmd="italic" title="Italic (Ctrl+I)"><i>I</i></button>
          <button data-cmd="insertUnorderedList" title="Bulleted list">• List</button>
          <span class="np-sp"></span>
          <button data-act="quote" class="np-q" title="Insert the passage selected in the text, with a citation">❝ Insert quote</button>
        </div>
        <div class="np-ed lf-ed" contenteditable="true" spellcheck="true" aria-label="Your notes" data-ph="Write as you read. Select a passage and choose “Insert quote” to bring it in with a citation."></div>
        <p class="lf-foot">Saved in this browser<span class="lf-saved"></span></p>
      </aside>`;
    document.body.appendChild(ui);
    const ed = ui.querySelector('.lf-ed'), notes = ui.querySelector('.lf-notes'), nb = ui.querySelector('.lf-nb'), saved = ui.querySelector('.lf-saved');
    ed.innerHTML = sanitize(readNote(o));
    let tmr = 0, range = null, lastSel = '';
    const save = () => { clearTimeout(tmr); tmr = setTimeout(() => { saved.textContent = writeNote(o, ed.innerText.trim() ? ed.innerHTML : '') ? ' · saved ' + new Date().toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) : ' · not saved: storage full'; }, 350); };
    ui._flush = () => { if (tmr) { clearTimeout(tmr); writeNote(o, ed.innerText.trim() ? ed.innerHTML : ''); } };
    ed.addEventListener('input', save);
    ed.addEventListener('paste', e => { e.preventDefault(); document.execCommand('insertText', false, (e.clipboardData || window.clipboardData).getData('text/plain')); });
    ed.addEventListener('drop', e => e.preventDefault());
    const keep = () => { const s = getSelection(); if (s.rangeCount && ed.contains(s.getRangeAt(0).commonAncestorContainer)) range = s.getRangeAt(0).cloneRange(); };
    ed.addEventListener('keyup', keep); ed.addEventListener('mouseup', keep); ed.addEventListener('blur', keep);
    // remember the last passage selected in the text: tapping the button on a phone clears the selection first
    const onSel = () => { const s = getSelection(); if (s.rangeCount && !s.isCollapsed && o.target.contains(s.getRangeAt(0).commonAncestorContainer)) lastSel = s.toString().replace(/\s+/g, ' ').trim(); };
    document.addEventListener('selectionchange', onSel);
    ui._off = () => document.removeEventListener('selectionchange', onSel);
    const setOpen = open => {
      notes.hidden = !open; nb.setAttribute('aria-pressed', String(open)); nb.classList.toggle('on', open);
      document.body.classList.toggle('lf-notes-on', open);
    };
    ui._open = setOpen;
    ui._quote = (text, cite, hash) => {
      setOpen(true);
      const html = `<blockquote>“${esc(text)}”</blockquote><p class="np-cite">— ${esc(cite)} (<a href="${esc(location.origin + location.pathname + hash)}">Lex Constitutio</a>)</p><p><br></p>`;
      ed.focus();
      const s = getSelection();
      if (range && ed.contains(range.commonAncestorContainer)) { s.removeAllRanges(); s.addRange(range); }
      else { const r = document.createRange(); r.selectNodeContents(ed); r.collapse(false); s.removeAllRanges(); s.addRange(r); }
      if (!document.execCommand('insertHTML', false, html)) ed.insertAdjacentHTML('beforeend', html);
      keep(); save(); say('Quote added to your notes');
    };
    ui.addEventListener('mousedown', e => { if (e.target.closest('.lf-tools button')) e.preventDefault(); });
    ui.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.classList.contains('lf-x')) return exit(true);
      if (b.classList.contains('lf-nb')) { const open = notes.hidden; setOpen(open); try { localStorage.setItem('cl-focus-notes', open ? '1' : '0'); } catch (err) {} if (open) ed.focus(); return; }
      if (b.dataset.cmd) { ed.focus(); document.execCommand(b.dataset.cmd); save(); return; }
      if (b.dataset.act === 'quote') {
        const s = getSelection();
        const t = s.rangeCount && !s.isCollapsed && o.target.contains(s.getRangeAt(0).commonAncestorContainer) ? s.toString().replace(/\s+/g, ' ').trim() : lastSel;
        if (!t) return say('Select a passage in the text first');
        lastSel = '';
        ui._quote(t.length > 2000 ? t.slice(0, 2000) + '…' : t, o.cite || o.title, o.href(o.ch));
      }
    });
    setOpen(pref());
    return ui;
  }

  /* ------------------------------------------------------------------ entering and leaving */
  function enter(o) {
    if (st) exit(false);
    if (!o.target || !o.target.isConnected) return;
    const y = scrollY, hidden = [], anc = [];
    let anchor = null;
    if (o.target.getBoundingClientRect().top < 80) {
      const el = [...o.target.querySelectorAll('p, h1, h2, h3, h4, li, blockquote, .pdf-page, .usc-b, .ac-unit')].find(x => x.getBoundingClientRect().bottom > 90);
      if (el) anchor = { el, off: Math.min(0, el.getBoundingClientRect().top - 90) };
    }
    const hide = el => { if (!el.classList.contains('lf-hide')) { el.classList.add('lf-hide'); hidden.push(el); } };
    document.querySelectorAll(`body > :is(${CHROME})`).forEach(hide);
    // inside the page: hide everything beside the text and beside each of its ancestors, except pop-ups
    for (let el = o.target; el && el !== document.body; el = el.parentElement) {
      if (el !== o.target) { el.classList.add('lf-anc'); anc.push(el); }
      const p = el.parentElement;
      if (!p || p === document.body) break;
      [...p.children].forEach(c => { if (c !== el && !/^(SCRIPT|STYLE|TEMPLATE)$/.test(c.tagName) && !KEEP.test(c.className || '')) hide(c); });
    }
    if (o.hide) o.target.querySelectorAll(o.hide).forEach(hide);
    o.target.classList.add('lf-target'); o.target.classList.toggle('lf-wide', !!o.wide);
    // sticky bars inside readers sit under the site header (--bk-top): put them under the focus bar instead
    const vars = [];
    [o.target, ...o.target.querySelectorAll('[style*="--bk-top"]')].forEach(el => { const v = el.style.getPropertyValue('--bk-top'); if (v) { vars.push([el, v]); el.style.setProperty('--bk-top', BAR + 'px'); } });
    document.body.classList.add('lf-on');
    // side by side: this side takes the whole screen (now, while the click still allows full screen)
    const H = host(); if (H) { try { H.focusFrame(window, true); } catch (e) {} }
    const ui = buildUi(o);
    st = { o, hidden, anc, ui, y, vars };
    // open at the same passage: the block that was at the top of the window, or the start of the text
    if (anchor) window.scrollTo(0, Math.max(0, anchor.el.getBoundingClientRect().top + scrollY - BAR - 12 - anchor.off));
    else window.scrollTo(0, 0);
    if (window.LexAnnot && LexAnnot.hidePop) LexAnnot.hidePop();
    dispatchEvent(new Event('resize'));
  }
  function exit(restore) {
    if (!st) return;
    const { o, hidden, anc, ui, y, vars } = st;
    ui._flush(); ui._off(); ui.remove();
    hidden.forEach(el => el.classList.remove('lf-hide'));
    anc.forEach(el => el.classList.remove('lf-anc'));
    o.target.classList.remove('lf-target', 'lf-wide');
    vars.forEach(([el, v]) => el.style.setProperty('--bk-top', v));
    document.body.classList.remove('lf-on', 'lf-notes-on');
    st = null;
    // side by side: the sides come back (after a link inside the text, only if focus doesn't come back on for the next view)
    const H = host(); if (H) { try { H.focusFrame(window, false, !restore); } catch (e) {} }
    if (window.LexAnnot && LexAnnot.reloadNotes) LexAnnot.reloadNotes();
    if (restore && o.target.isConnected) window.scrollTo(0, y);
    dispatchEvent(new Event('resize'));
    if (restore && o.btn && o.btn.isConnected) o.btn.focus({ preventScroll: true });
  }
  // runs before the app's own router (this file loads first): links inside the text keep focus on for the next view of it
  addEventListener('hashchange', () => { if (!st) return; again = { doc: st.o.doc, t: Date.now() }; exit(false); });
  document.addEventListener('keydown', e => {
    if (!st || e.key !== 'Escape' || e.defaultPrevented) return;
    if (document.querySelector('.hl-pop:not([hidden]), .op-pop:not([hidden]), .ac-pop:not([hidden])')) return;   // Esc closes the pop-up first
    exit(true);
  });

  window.LexFocus = {
    button: () => `<button type="button" class="btn btn-ghost btn-sm lf-btn" title="Read without the rest of the site, with notes beside the text (Esc to leave)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg>Focus</button>`,
    attach(btn, opts) {
      if (!btn) return;
      const o = Object.assign({ ch: '_', chLabel: '', author: '', href: () => location.hash }, opts, { btn });
      btn.addEventListener('click', () => enter(o));
      if (again && again.doc === o.doc && Date.now() - again.t < 6000) { again = null; requestAnimationFrame(() => enter(o)); }
    },
    active: () => !!st,
    quote(text, cite, hash) { if (st) st.ui._quote(text, cite, hash); },
    exit: () => exit(true),
  };
})();
