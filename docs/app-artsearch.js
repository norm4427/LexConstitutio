/* Word search in the Articles tab without the full article list. app.js loads this file for the first word search and calls
   prepare(pq) with its parsed query; that downloads only the index files of the query's words (docs/data/as/, written by
   scripts/build_article_search.py, which explains the format), usually well under 100 KB. The result scores an article by
   its place in the list, with the weights of scoreArticle in app.js. Phrases differ a little: one starts at a whole word, so
   "equal protection" does not match "unequal protection"; its last word may be longer ("first amendment" matches "first
   amendments"); and punctuation inside it matches any punctuation ("U.S.C." and "U. S. C."). prepare rejects when the index can't answer; app.js then loads the full list. */
(() => {
  'use strict';
  const MAX_FILES = 40;           // a fragment found inside hundreds of words ("tion") is cheaper to look up in the full list
  const load = f => window.LexCore.loadScriptOnce('data/as/' + f + '.js');
  const BARE = /[a-z0-9§](?:[a-z0-9§'-]*[a-z0-9§])?/g, isBare = w => !/^['-]|['-]$/.test(w);
  let big = null, vocab = null, frags = null;

  const ready = () => load('index').then(() => {
    if (big) return;
    const I = window.AS_INDEX;
    big = { m: new Map(I.m.map((w, i) => [w, i])), p: new Map(I.p.map((w, i) => [w, i])) };
  });
  const loadVocab = () => load('vocab').then(() => {
    if (vocab) return;
    vocab = window.AS_VOCAB.w.split('\n');
    frags = new Set(window.AS_VOCAB.frag.map(i => vocab[i]));
  });
  function file(kind, w) {
    if (big[kind].has(w)) return kind + '-w' + big[kind].get(w);
    let h = 0x811c9dc5;
    for (let i = 0; i < w.length; i++) h = Math.imul(h ^ w.charCodeAt(i), 0x01000193) >>> 0;
    return kind + '-' + h % window.AS_INDEX.shards;
  }
  const table = kind => window[kind === 'm' ? 'AS_M' : 'AS_P'] || {};
  // own keys only: the index holds words such as "constructor"
  const entry = (kind, w) => { const T = table(kind); return Object.hasOwn(T, w) ? T[w] : null; };

  /* The index entries that together cover a word: its own, or, when the word as typed is not in the index (part of a word,
     or a fragment), those of the words around it. fits(t, w) says which longer words count. */
  async function entries(kind, w, fits) {
    await load(file(kind, w));
    const own = entry(kind, w);
    if (own) return [own];
    await loadVocab();
    const found = vocab.filter(t => fits(t, w) && (kind === 'm' || isBare(t))).sort((a, b) => a.length - b.length), keep = [];
    // a word's entry already covers every longer word around it; a fragment's covers only itself
    for (const t of found) if (!keep.some(k => !frags.has(k) && fits(t, k))) keep.push(t);
    const files = new Set(keep.map(t => file(kind, t)));
    if (files.size > MAX_FILES) throw new Error('Too many words contain ' + w);
    await Promise.all([...files].map(load));
    return keep.map(t => {
      const e = entry(kind, frags.has(t) ? '~' + t : t);
      if (!e) throw new Error('Article search files are from different versions');
      return e;
    });
  }
  // calls each(next, article) for every article of an entry; next() reads the following number
  function read(b64, step) {
    const s = atob(b64), end = s.length;
    let i = 0;
    const next = () => { let n = 0, k = 0, b; do { b = s.charCodeAt(i++); n |= (b & 127) << k; k += 7; } while (b & 128); return n; };
    while (i < end) step(next);
  }

  const contains = new Map(), phrases = new Map();   // the answers so far: one byte of field bits per article
  const kept = (cache, key, make) => {
    if (!cache.has(key)) cache.set(key, make().catch(e => { cache.delete(key); throw e; }));
    return cache.get(key);
  };
  const holds = (t, w) => t.includes(w), begins = (t, w) => t.startsWith(w);
  // which fields of each article contain the word, also inside a longer one; bit 16: as a word of its own
  const word = w => kept(contains, w, async () => {
    if (w.length < 2 && !/\d/.test(w)) throw new Error('Not in the index: ' + w);
    const bits = new Uint8Array(window.AS_INDEX.n);
    for (const e of await entries('m', w, holds)) {
      let d = 0;
      read(e, next => { const v = next(); d += v >> 5; bits[d] |= v & 31; });
    }
    return bits;
  });
  // places of a word: Map article * 4 + field -> Map place -> 1 (after one space) or 0
  const places = (w, longer) => kept(phrases, (longer ? 'p ' : 'w ') + w, async () => {
    const at = new Map();
    // one- and two-letter words are matched only as whole words
    for (const e of await entries('p', w, longer && w.length > 2 ? begins : (t, k) => t === k)) {
      let d = 0;
      read(e, next => {
        const v = next(); d += v >> 2;
        for (let g = v & 3; g >= 0; g--) {
          const c = next(), key = d * 4 + (c & 3);
          let n = 0, m = at.get(key);
          for (let k = c >> 2; k > 0; k--) {
            const x = next(); n += x >> 2;
            if (x & 2 && !longer) continue;
            if (!m) at.set(key, m = new Map());
            m.set(n, x & 1);
          }
        }
      });
    }
    return at;
  });
  // which fields contain the text: its words side by side, separated as typed (one space, or anything else)
  function phrase(text, whole) {
    const parts = [...text.matchAll(BARE)];
    if (!parts.length) return Promise.reject(new Error('No words in ' + text));
    if (parts.length === 1) return word(parts[0][0]);
    return kept(phrases, (whole ? '= ' : '" ') + text, async () => {
      const last = parts.length - 1, open = !whole && parts[last].index + parts[last][0].length === text.length;
      const lists = await Promise.all(parts.map((p, i) => places(p[0], i === last && open)));
      const spaced = parts.map((p, i) => i && text.slice(parts[i - 1].index + parts[i - 1][0].length, p.index) === ' ' ? 1 : 0);
      const bits = new Uint8Array(window.AS_INDEX.n), rare = lists.reduce((r, l, i) => l.size < lists[r].size ? i : r, 0);
      for (const [key, seen] of lists[rare]) {
        const here = lists.map(l => l.get(key));
        if (here.some(h => !h)) continue;
        for (const n of seen.keys()) {
          if (here.every((h, i) => { const sp = h.get(n - rare + i); return sp !== undefined && (!i || sp === spaced[i]); })) { bits[key >> 2] |= 1 << (key & 3); break; }
        }
      }
      return bits;
    });
  }

  const weigh = (b, t, a, k, ab) => (b & 1 ? t : 0) + (b & 2 ? a : 0) + (b & 4 ? k : 0) + (b & 8 ? ab : 0);
  async function prepare(pq) {
    await ready();
    const all = (list, f) => Promise.all(list.map(f));
    const [terms, quoted, ors, not, whole] = await Promise.all([
      all(pq.terms, word), all(pq.phrases, p => phrase(p)), all(pq.ors || [], alts => all(alts, p => phrase(p))),
      all(pq.not || [], n => phrase(n, true)), pq.whole ? phrase(pq.whole) : null
    ]);
    const alone = (pq.not || []).map(n => (n.match(BARE) || []).length === 1);
    // scoreArticle in app.js, on the field bits
    return i => {
      let score = 0;
      for (let k = 0; k < not.length; k++) if (alone[k] ? not[k][i] & 16 : not[k][i]) return 0;
      for (const alts of ors) {
        let best = 0;
        for (const b of alts) best = Math.max(best, weigh(b[i], 12, 10, 5, 3));
        if (!best) return 0;
        score += best;
      }
      for (const b of quoted) { const s = weigh(b[i], 12, 10, 5, 3); if (!s) return 0; score += s; }
      for (const b of terms) { const s = weigh(b[i], 6, 5, 3, 1); if (!s) return 0; score += s; }
      if (whole) score += whole[i] & 1 ? 20 : whole[i] & 12 ? 6 : 0;
      return score || 1;
    };
  }
  window.LexArtSearch = { prepare, warm: ready };
})();
