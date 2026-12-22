/* Find within the current reader without changing the markup used by citations and annotations. */
(() => {
  'use strict';
  const app = document.getElementById('app');
  const readers = '.op-text, .bk-text, .reader-body, #code-pane > .usc-text';
  const visible = el => el.getClientRects().length > 0;
  let closeFind = null;

  function matches(root, query) {
    // Map offsets back to text nodes so a phrase can span links, italics and highlights.
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes = [], offsets = [];
    let text = '', block;
    for (let n; (n = walker.nextNode());) {
      const el = n.parentElement;
      if (el.closest('[hidden],script,style,button,summary,.op-pg')) continue;
      const b = el.closest('p,li,td,th,h2,h3,h4,.op-note');
      if (b !== block) text += '\0';
      block = b;
      offsets.push(text.length);
      nodes.push(n);
      text += n.data;
    }
    const re = new RegExp(query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'giu');
    const hits = [];
    let i = 0;
    for (const m of text.matchAll(re)) {
      while (offsets[i + 1] <= m.index) i++;
      const r = new Range();
      r.setStart(nodes[i], m.index - offsets[i]);
      const end = m.index + m[0].length;
      while (offsets[i + 1] < end) i++;
      r.setEnd(nodes[i], end - offsets[i]);
      hits.push(r);
    }
    return hits;
  }

  function openFind(root, trigger) {
    closeFind?.();
    const bar = document.createElement('div');
    bar.className = 'lc-find';
    bar.setAttribute('role', 'search');
    bar.innerHTML = '<input type="search" placeholder="Find in this document" aria-label="Find in this document">' +
      '<output aria-live="polite"></output><button type="button" aria-label="Previous match">↑</button>' +
      '<button type="button" aria-label="Next match">↓</button><button type="button" aria-label="Close find">×</button>';
    document.body.append(bar);
    const input = bar.querySelector('input'), count = bar.querySelector('output');
    const [prev, next, close] = bar.querySelectorAll('button');
    let hits = [], index = 0;
    function show(step) {
      const n = hits.length;
      prev.disabled = next.disabled = !n;
      index = n ? (index + step + n) % n : 0;
      count.textContent = !input.value.trim() ? '' : n ? (index + 1) + ' / ' + n : '0 matches';
      CSS.highlights?.delete('lc-current');
      if (!n) return;
      const r = hits[index];
      const parent = r.startContainer.parentElement;
      const details = parent.closest('details');
      if (details) details.open = true;
      if (CSS.highlights) CSS.highlights.set('lc-current', new Highlight(r));
      else { const s = getSelection(); s.removeAllRanges(); s.addRange(r); }
      const rect = r.getBoundingClientRect();
      window.scrollBy(0, rect.top - innerHeight * .45);
    }
    function search() {
      const q = input.value.trim();
      hits = q ? matches(root, q) : [];
      index = 0;
      if (CSS.highlights) {
        const all = new Highlight();
        for (const hit of hits) all.add(hit);
        CSS.highlights.set('lc-all', all);
      } else getSelection().removeAllRanges();
      show(0);
    }
    closeFind = () => {
      CSS.highlights?.delete('lc-all');
      CSS.highlights?.delete('lc-current');
      if (!CSS.highlights) getSelection().removeAllRanges();
      bar.remove();
      closeFind = null;
      trigger.focus({ preventScroll: true });
    };
    prev.onclick = () => show(-1);
    next.onclick = () => show(1);
    close.onclick = closeFind;
    input.oninput = search;
    bar.onkeydown = e => {
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closeFind(); }
      else if (e.key === 'Enter' && e.target === input) { e.preventDefault(); show(e.shiftKey ? -1 : 1); }
    };
    search();
    input.focus();
  }

  // Readers load asynchronously, including inside case tabs.
  function mount(root) {
    if (root.previousElementSibling?.classList.contains('lc-find-open')) return;
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'btn btn-ghost btn-sm lc-find-open';
    button.textContent = 'Find in this document';
    button.onclick = () => openFind(root, button);
    root.before(button);
  }
  new MutationObserver(records => {
    for (const record of records) for (const node of record.addedNodes) {
      if (node.nodeType !== 1) continue;
      if (node.matches(readers)) mount(node);
      node.querySelectorAll(readers).forEach(mount);
    }
    if (closeFind && ![...app.querySelectorAll('.lc-find-open')].some(visible)) closeFind();
  }).observe(app, {childList: true, subtree: true, attributes: true, attributeFilter: ['hidden']});
  window.addEventListener('hashchange', () => closeFind?.());

  const help = document.createElement('dialog');
  help.className = 'lc-keys';
  help.setAttribute('aria-labelledby', 'lc-key-title');
  help.innerHTML = '<h2 id="lc-key-title">Keyboard shortcuts</h2>' +
    '<p><kbd>/</kbd> or <kbd>Ctrl + K</kbd> Search: pages, cases, code sections</p><p><kbd>[</kbd> <kbd>]</kbd> Previous or next tab</p>' +
    '<p><kbd>J</kbd> <kbd>K</kbd> Next or previous search result</p><p><kbd>Enter</kbd> Open focused result</p>' +
    '<p><kbd>F</kbd> Find in the open reader</p><p><kbd>Enter</kbd> Next match · <kbd>Shift + Enter</kbd> Previous</p>' +
    '<p><kbd>?</kbd> Shortcuts · <kbd>Esc</kbd> Close</p><button type="button" class="btn btn-ghost">Close</button>';
  document.body.append(help);
  help.querySelector('button').onclick = () => help.close();
  document.getElementById('lc-key-help').onclick = () => help.showModal();

  // Ctrl+K (Cmd+K on a Mac) goes to the search box from anywhere, a text box included; editors that use it for links keep it
  document.addEventListener('keydown', e => {
    if (e.defaultPrevented || e.key.toLowerCase() !== 'k' || !(e.ctrlKey || e.metaKey) || e.altKey || e.shiftKey ||
        e.target.isContentEditable || document.querySelector('dialog[open], [aria-modal="true"]:not([hidden])')) return;
    const search = document.getElementById('topsearch-input');
    if (visible(search)) { e.preventDefault(); search.focus(); search.select(); }
  });

  document.addEventListener('keydown', e => {
    if (e.defaultPrevented || e.isComposing || e.ctrlKey || e.metaKey || e.altKey ||
        e.target.isContentEditable || e.target.closest('input,select,textarea,[role="textbox"]') ||
        document.querySelector('dialog[open], [aria-modal="true"]:not([hidden])')) return;
    const key = e.key.toLowerCase();
    if (key === '?') { e.preventDefault(); help.showModal(); return; }
    if (key === '/') {
      const search = document.getElementById('topsearch-input');
      if (visible(search)) { e.preventDefault(); search.focus(); search.select(); }
      return;
    }
    if (key === 'f') {
      const button = [...app.querySelectorAll('.lc-find-open')].find(visible);
      if (button) { e.preventDefault(); button.click(); }
      return;
    }
    const tab = key === '[' || key === ']';
    let items;
    if (tab) {
      const selector = '[role="tablist"]:not(.rc-chips),.mylist-tabs,.op-toc,.dc-by nav,.subtabs';
      const group = e.target.closest(selector) || [...app.querySelectorAll('[role="tablist"]:not(.rc-chips),.mylist-tabs')].find(visible)
        || [...app.querySelectorAll(selector)].find(visible);
      if (!group) return;
      items = [...group.querySelectorAll('a[href],button:enabled')].filter(visible);
    } else if ((key === 'j' || key === 'k') && /^#\/search(?:\?|$)/.test(location.hash)) {
      items = [...app.querySelectorAll('.sx-best h2 a,.sx-row,.card h3 a')].filter(visible);
    } else return;
    if (!items.length) return;
    e.preventDefault();
    const backwards = key === '[' || key === 'k';
    const i = tab ? items.findIndex(el => el.matches('.on,[aria-selected="true"],[aria-current="page"]')) : items.indexOf(document.activeElement);
    const target = items[((i < 0 && backwards ? 0 : i) + (backwards ? -1 : 1) + items.length) % items.length];
    target.focus();
    if (tab) target.click();
    else target.scrollIntoView({block: 'center'});
  });
})();
