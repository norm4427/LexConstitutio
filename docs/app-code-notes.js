/* The editors' footnotes of the U.S. Code ("So in original. Probably should be ...", "See References in Text note below."), which
   the stored text of a section carries in line. LexCodeNotes.lift(sec) takes them out of sec.b, leaves an empty <sup> marker with
   the note's number in their place, and keeps the notes in sec.fn. Used by app-code.js and app-search-text.js. Test: tests/code-notes.cjs */
(function () {
  'use strict';
  const NN = '\u202f';                                                       // sets off a footnote's number in the stored text
  const ABBR = '\\b(?:[Ss]ub)?(?:[Ss]ecs?|[Pp]ars?|[Cc]ls?|[Cc]hs?|[Pp]ts?|[Aa]rts?|U\\.S\\.C|Pub|Stat|No)\\.(?=\\s?(?:<[^>]*>|[(\\dA-Z]))';
  // one sentence: a period in a quotation, a link, an abbreviation or a number does not end it, unless the quotation's own period does
  const SENT = `(?:“[^”]*”|<[^>]*>|${ABBR}|[^.“<]|\\.(?=\\d))*?(?:\\.(?!\\d)|“[^”]*\\.”(?=\\s+[^a-z\\s]|$))`;
  const NOTE = new RegExp(`${NN}?(\\d{1,2})\\1${NN}(?=See |So in |[A-Z][a-z ]{0,40} so in original)(${SENT})`, 'g');
  const NEXT = new RegExp(`^\\s${SENT}`);
  // a second sentence belongs to the note only when it speaks as the Code's editors do; anything else is the law again
  const EDITOR = /\b[Pp]robably\b|\b(?:has|have|was|were) (?:been )?enacted\.$|^\s(?:There (?:is|are) (?:no|two|three)|See .{0,60}\bnotes? below\.$|Another .{0,40}\bis set out|(?:The|No|Subsec|Par|Cl)\b.{0,90}\bdoes not (?:appear|contain))/;
  const esc = s => s.replace(/<[^>]+>/g, '').replace(/&(?!\w+;|#\d+;)/g, '&amp;').replace(/"/g, '&quot;').trim();

  function lift(sec) {
    if (!sec || sec.fn || !sec.b) return sec;
    const fn = [], last = {};                                                // last: the Code's own number -> the note's place in fn
    const mark = i => `<sup class="usc-fn" data-n="${i}" role="button" tabindex="0" aria-label="Note ${i}: ${esc(fn[i - 1])}" title="${esc(fn[i - 1])}"></sup>`;
    for (const x of sec.b) {
      if (typeof x[2] !== 'string' || !/\u202f|<sup>\d/.test(x[2])) continue;
      let t = x[2], out = '', m, at = 0;
      NOTE.lastIndex = 0;
      while ((m = NOTE.exec(t))) {
        let end = NOTE.lastIndex, note = m[2], n;
        while ((n = NEXT.exec(t.slice(end))) && EDITOR.test(n[0]) && n[0].length < 260) { note += n[0]; end += n[0].length; }
        fn.push(note.trim()); last[m[1]] = fn.length;
        out += t.slice(at, m.index) + mark(fn.length);
        at = NOTE.lastIndex = end;
      }
      t = out + t.slice(at);
      // the same note marked again further on
      x[2] = t.replace(/\s?<sup>(\d{1,2})<\/sup>(?!\s?⁄)|\u202f(\d{1,2})(?=[\s,.;:)]|$)/g, (s, a, b) => last[a || b] ? mark(last[a || b]) : s);
    }
    sec.fn = fn;
    return sec;
  }

  const listHtml = sec => sec.fn && sec.fn.length
    ? `<details class="usc-fns"><summary>${sec.fn.length === 1 ? 'Editors’ note' : 'Editors’ notes'} on this text (${sec.fn.length})</summary><ol>${sec.fn.map(x => `<li>${x}</li>`).join('')}</ol></details>` : '';

  // a tap or Enter on a marker opens the list at its note
  function wire(pane) {
    const go = e => {
      const s = e.target.closest && e.target.closest('.usc-fn'), box = pane.querySelector('.usc-fns');
      if (!s || !box || e.type === 'keydown' && e.key !== 'Enter' && e.key !== ' ') return;
      e.preventDefault(); box.open = true;
      const li = box.querySelectorAll('li')[s.dataset.n - 1];
      box.querySelectorAll('li.on').forEach(x => x.classList.remove('on'));
      if (li) { li.classList.add('on'); li.scrollIntoView({ block: 'center', behavior: 'smooth' }); }
    };
    const t = pane.querySelector('.usc-text');
    if (t && pane.querySelector('.usc-fns')) { t.addEventListener('click', go); t.addEventListener('keydown', go); }
  }
  window.LexCodeNotes = { lift, listHtml, wire };
})();
