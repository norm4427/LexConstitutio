/* Searching inside the decisions that cite a case: a box on Supreme Court, appeals and state case pages. The reader's words
   become an ordinary search of the opinions (#/search?type=mention or stateop) for decisions that give the case's citation
   and use the words in a paragraph that names it, so filters, Newest first, Circuit by circuit and Follow all work on it. */
(function () {
  'use strict';
  const C = window.LexCore, { esc, hashFor } = C;
  const GOV = /^(united states|people|state|commonwealth|city|county|town|village|in re|ex parte|commissioner|comm’?'?r|secretary|sec’?'?y|attorney general|department|dep’?'?t|board|bd\.)\b/i;
  const PLACE = /^(alabama|alaska|arizona|arkansas|california|colorado|connecticut|delaware|florida|georgia|hawaii|idaho|illinois|indiana|iowa|kansas|kentucky|louisiana|maine|maryland|massachusetts|michigan|minnesota|mississippi|missouri|montana|nebraska|nevada|new (hampshire|jersey|mexico|york)|(north|south) (carolina|dakota)|ohio|oklahoma|oregon|pennsylvania|rhode island|tennessee|texas|utah|vermont|(west )?virginia|washington|wisconsin|wyoming|district of columbia)$/i;
  /* the name later opinions are likely to use: the surname, or the first words, of the first party that isn't a government */
  function shortName(name) {
    const full = window.LexCite ? LexCite.caseName(name) : name;
    for (const p of full.replace(/\s*\(\d+\)$/, '').replace(/^(in re|ex parte)\s+/i, '').split(/ v\. /)) {
      const s = p.trim().split(/,| ex rel\./)[0], out = [];
      if (GOV.test(s) || PLACE.test(s)) continue;
      for (const w of s.split(/\s+/)) { if (/[.&’']|^(of|for|and|the)$/i.test(w) && !/^(of|for|and)$/i.test(w) || out.length === 5) break; out.push(w); }
      while (out.length && /^(of|for|and)$/i.test(out.at(-1))) out.pop();
      const x = out.join(' ').replace(/["()]/g, '');
      if (x.length > 2) return x;
    }
    return '';
  }
  const quote = s => /[^A-Za-z0-9]/.test(s) ? `"${s}"` : s, or = L => L.length > 1 ? `(${L.join(' OR ')})` : L[0];
  /* name, cites -> the query for some words. A long name is often shortened, so the volume ("600 U.S.") may stand in for it.
     Quotes and connectors stay as written; plain words are looked for in any form. */
  function query(name, cites, words, typed) {
    const n = shortName(name), vols = cites.filter(c => !/^(1[89]|20)\d\d[ -]/.test(c)).map(c => c.replace(/ \d+$/, ''));
    const near = [...(n ? [quote(n)] : []), ...(n && n.split(' ').length < 3 ? [] : vols.map(quote))], at = near.length ? or(near) : or(cites.map(quote));
    return `${or(cites.map(quote))} AND (${at} /p ${typed || `(${words})`})`;
  }
  // a volume, a reporter and a page, or a public domain cite; a slip opinion has none
  const citesOf = L => [...new Set(L.filter(Boolean).flatMap(x => x.split(/, (?=\d)/)))].filter(c => /^\d+ [A-Z][\w.’' ]*? \d+$|^\d{4}-Ohio-\d+$/.test(c));

  /* el: where the box goes; c: { name, cites, state } (state: the state whose courts are likeliest to cite it) */
  function mount(el, c) {
    const cites = citesOf(c.cites);
    if (!el || !cites.length) return;
    el.classList.add('panel');
    el.innerHTML = `<form class="cs-form" role="search"><label for="cs-q">Search inside the decisions citing this case</label>
      <div class="cs-row"><input class="input" id="cs-q" type="search" required placeholder="${esc(c.eg || 'Words to find near the citation')}" autocomplete="off">
      <select class="select" aria-label="Courts"><option value="mention">Federal courts</option><option value="stateop"${c.state ? ' selected' : ''}>State courts</option></select>
      <button class="btn btn-primary btn-sm" type="submit">Search</button></div><p class="muted-line" role="status"></p></form>`;
    const form = el.querySelector('form'), say = el.querySelector('[role=status]');
    form.onsubmit = async e => {
      e.preventDefault();
      const words = form.querySelector('input').value.trim(), type = form.querySelector('select').value;
      if (!words) return;
      say.textContent = 'Preparing the search…';
      try {
        await Promise.all(['app-search-text.js', 'app-boolean.js', 'app-state-survey.js'].map(f => C.loadScriptOnce(f)));
        const X = type === 'stateop' ? window.LexText.state : window.LexText;
        await X.ensure();
        const typed = window.LexBool.detect(words) || /"/.test(words) ? '' : await window.LexSurvey.typed(words, X);
        const q = query(c.name, cites, words, typed);
        window.LexBool.parse(q);
        say.textContent = '';
        location.hash = hashFor('search', { q, type });
      } catch (err) { say.textContent = /load|fetch|network/i.test(err.message) ? 'The opinion index couldn’t load. Try again.' : err.message; }
    };
  }
  window.LexCitingSearch = { mount, query, shortName, citesOf };
})();
