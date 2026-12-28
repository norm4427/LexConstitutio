/* Links to the legal issue pages (#/issue/i<code>) from search results and Compare two cases name an issue the page has.
   node tests/issue-links.cjs */
'use strict';
const fs = require('fs'), path = require('path'), ROOT = path.join(__dirname, '..'), read = f => fs.readFileSync(path.join(ROOT, f), 'utf8');
global.window = global;
for (const f of ['docs/data/issues.js', 'docs/data/sx/meta.js']) (0, eval)(read(f));
const bad = [], ok = h => /^#\/issue\/i\d+$/.test(h) && window.ISSUES.i[h.slice(9)];
// the prefix search puts before a stored code: the page, the builder that takes it off, and the search checker
for (const f of ['docs/app-search.js', 'scripts/build_search_v2.py', 'scripts/search_eval.js']) {
  const m = /['"]?issue['"]?: '(#\/issue\/[^']*)'/.exec(read(f));
  if (!m || m[1] !== '#/issue/i') bad.push(`${f}: issue links begin ${m && m[1]}`);
}
const [a, b] = SX_META.types.issue, B = SX_META.block;
let n = 0;
for (let d = a; d < b; d++) {
  const k = Math.floor(d / B);
  if (!window.SX_D || !SX_D[k]) (0, eval)(read(`docs/data/sx/d-${k}.js`));
  const t = SX_D[k][d % B][2], h = t[0] === '#' ? t : '#/issue/i' + t;
  n++;
  if (!ok(h)) bad.push(`search record ${d}: ${h}`);
}
// no page writes the link without its letter
for (const f of fs.readdirSync(path.join(ROOT, 'docs')).filter(f => /^app.*\.js$/.test(f)))
  for (const m of read('docs/' + f).matchAll(/href="#\/issue\/(?![ia]|\$\{esc\(key\)\})[^"]{0,40}/g)) bad.push(`docs/${f}: ${m[0]}`);
console.log(`issue links: ${n} search records${bad.length ? `; ${bad.length} wrong\n  ` + bad.slice(0, 10).join('\n  ') : ''}`);
process.exit(bad.length ? 1 : 0);
