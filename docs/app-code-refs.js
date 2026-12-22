/* References inside a U.S. Code section to its own parts: "subsection (b)(3)", "paragraph (2) of subsection (a)", "clauses (i) through
   (iii)". The House's text links other sections but not these. Each becomes a link only when the section on the page has that exact
   part, read from where the words stand ("paragraph (2)" inside subsection (d) is (d)(2)); a reference to another section or an
   earlier version is left alone. A part that another one overrides ("Notwithstanding subsection (a)", "Subsection (a) shall not
   apply") gets a "Limited by" line. Called by app-code.js: LexCodeRefs.link(root, hrefFor). Test: node tests/code-refs.cjs */
(function () {
  'use strict';
  const UNIT = ['subsection', 'paragraph', 'subparagraph', 'clause', 'subclause', 'item'];
  const ID = '\\([0-9A-Za-z]{1,6}(?:-[0-9A-Za-z]{1,2})?\\)', IDS = `(?:${ID}\\s?)*${ID}`, SEP = '(?:\\s*,\\s*(?:and\\/or|and|or)?\\s*|\\s+(?:and\\/or|and|or|through|to)\\s+)';
  const RX = new RegExp(`\\b(${UNIT.join('|')})(s?)\\s+(${IDS}(?:${SEP}${IDS})*)`, 'gi');
  const OUTER = new RegExp(`^,?\\s+(?:of|in|under)\\s+(${UNIT.join('|')})\\s+(${IDS})`, 'i');
  const HERE = new RegExp(`^,?\\s+(?:of|in|under)\\s+(?:this|such|that)\\s+(?:section|${UNIT.join('|')})\\b(?!\\s+\\d)`, 'i');
  const parts = s => (s.match(/[0-9A-Za-z-]+/g) || []);
  const kind = x => /^\d/.test(x) ? 'n' : /^[a-z]/.test(x) ? 'l' : 'u';

  /* the references in one block of text. ctx: the block's own path (['a','1']); has(path): the section has that part;
     top: the level its outermost parts are (0 subsections, 1 paragraphs). -> [{a, b, path, limits}] offsets into the text */
  function find(text, ctx, has, top) {
    const out = [];
    const depth = u => UNIT.indexOf(u.toLowerCase()) - top;          // how many parts stand before this one in a path
    const under = (unit, base) => { const d = depth(unit); return d >= 0 && base.length >= d ? base.slice(0, d) : null; };
    for (const m of text.matchAll(RX)) {
      const before = text.slice(Math.max(0, m.index - 80), m.index), end = m.index + m[0].length, after = text.slice(end, end + 200);
      if (/\b(?:former|repealed|redesignated|original|then)\s+$/i.test(before)) continue;
      let base = under(m[1], ctx);
      const o = OUTER.exec(after);
      let tail = after;
      if (o) {                                                        // "of subsection (a)"
        const b = under(o[1], ctx);
        base = b && [...b, ...parts(o[2])];
        if (base && (!has(base) || base.length !== depth(m[1]))) base = null;
        tail = after.slice(o[0].length);
      }
      // "of section 552a of title 5", "of the Clayton Act", "of rule 12": not this section's parts
      const here = HERE.exec(tail);
      if (/^,?\s+of\s/i.test(tail) && !here) continue;
      if (here && /\b(?:such|that)\s+section\b/i.test(here[0])) continue;
      if (/^\s*(?:\)|,)?\s*\(?as (?:in effect|it existed|such .{0,40} was in effect)/i.test(tail)) continue;
      if (!base) continue;
      const list = [...m[3].matchAll(new RegExp(IDS, 'g'))], at = end - m[3].length;
      let first = null, prev = null, good = [];
      for (const x of list) {
        const ids = parts(x[0]);
        let path = [...base, ...ids];
        // "subsection (a)(1) and (2)": the second is a sibling of the last part named
        if (prev && kind(ids[0]) !== kind(first[0]) || prev && !has(path)) {
          const sib = [...prev.slice(0, -1), ...ids];
          if (kind(prev[prev.length - 1]) === kind(ids[0])) path = sib;
        }
        if (!first) first = ids;
        if (!has(path)) { good = []; break; }                          // one part that isn't here puts the whole phrase in doubt
        prev = path;
        good.push({ a: good.length ? at + x.index : m.index, b: at + x.index + x[0].length, path });
      }
      const over = /\bnotwithstanding\s+$/i.test(before) || (/^\s*(?:shall|does|do)\s+not\s+apply\b/i.test(tail) && !/\b(?:in|under|by|to|of|with|and|or)\s+$/i.test(before));
      for (const g of good) out.push(over ? { ...g, limits: 1 } : g);
    }
    return out;
  }
  // 0 when the section is made of subsections (a), (b); 1 when it starts at paragraphs (1), (2)
  const level = tops => tops.length && tops.every(x => /^\d/.test(x)) ? 1 : 0;

  function link(root, hrefFor) {
    const blocks = [...root.querySelectorAll('.usc-b[data-a]')];
    if (!blocks.length) return 0;
    const byPath = new Map();
    for (const b of blocks) if (!byPath.has(b.dataset.a)) byPath.set(b.dataset.a, b);
    const has = p => byPath.has(p.join('/')), top = level([...new Set(blocks.map(b => b.dataset.a.split('/')[0]))]);
    const limited = new Map();
    let n = 0, ctx = [];
    for (const b of root.querySelectorAll('.usc-b')) {
      ctx = b.dataset.a ? b.dataset.a.split('/') : ctx;               // a line after a list belongs to the part it follows
      const nodes = [], w = document.createTreeWalker(b, NodeFilter.SHOW_TEXT);
      let text = '';
      while (w.nextNode()) { nodes.push([text.length, w.currentNode]); text += w.currentNode.nodeValue; }
      for (const r of find(text, ctx, has, top).reverse()) {
        const i = nodes.findLastIndex(x => x[0] <= r.a), [at, node] = nodes[i];
        if (r.b > at + node.nodeValue.length || node.parentNode.closest('a')) continue;
        const range = document.createRange(), a = document.createElement('a');
        range.setStart(node, r.a - at); range.setEnd(node, r.b - at);
        const path = r.path.join('/');
        a.href = hrefFor(path); a.className = 'usc-in';
        a.title = byPath.get(path).textContent.replace(/\s+/g, ' ').trim().slice(0, 300);
        range.surroundContents(a);
        n++;
        if (r.limits && b.dataset.a && path !== b.dataset.a && !b.dataset.a.startsWith(path + '/') && !path.startsWith(b.dataset.a + '/')) {
          if (!limited.has(path)) limited.set(path, new Map());
          limited.get(path).set(b.dataset.a, b);
        }
      }
    }
    for (const [path, by] of limited) {
      const s = document.createElement('span');
      s.className = 'usc-lim';
      s.append('Limited by ');
      [...by].slice(0, 6).forEach(([p, b], i) => {
        const a = document.createElement('a');
        a.href = hrefFor(p); a.textContent = '(' + p.split('/').join(')(') + ')'; a.title = b.textContent.replace(/\s+/g, ' ').trim().slice(0, 300);
        if (i) s.append(', ');
        s.append(a);
      });
      byPath.get(path).append(s);
    }
    return n;
  }
  const api = { link, find, level };
  if (typeof module !== 'undefined') module.exports = api; else window.LexCodeRefs = api;
})();
