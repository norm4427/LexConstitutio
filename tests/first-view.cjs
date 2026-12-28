// docs/app-first.js: made from the present app.js (scripts/build_first.py), and it draws the home page, a case and an article on its own.
const fs = require('fs'), path = require('path'), vm = require('vm'), assert = require('assert');
const read = f => fs.readFileSync(path.join(__dirname, '../docs', f), 'utf8').replace(/\r\n/g, '\n');
const first = read('app-first.js'), index = read('index.html');
const parts = ['app-research.js', 'app.js'].flatMap(f => [...read(f).matchAll(/^ *\/\/ first view: copy\n([\s\S]*?)^ *\/\/ first view: end\n/gm)].map(m => m[1]));
assert(parts.length > 20 && first.includes(parts.join('')), 'docs/app-first.js is out of date: run python scripts/build_first.py');

// index.html asks for these first, and hands the page to the others once it is drawn
const pageOf = /window\.lcFirstPage = (function \(\) \{[\s\S]*?\n    \});/.exec(index)[1];
const later = [...index.matchAll(/<script type="text\/plain" data-src="([^"?]+)\?v=/g)].map(m => m[1]);
for (const f of ['data/article-preview.js', 'data/site-stats.js', 'app-research.js', 'app.js']) assert(later.includes(f), `index.html does not load ${f}`);
assert(!/<script defer src="[^']/.test(index), 'index.html: a script outside the list would run before the first view');

const shard = id => { let h = 0x811c9dc5; for (const c of id) { h ^= c.charCodeAt(0); h = Math.imul(h, 0x01000193) >>> 0; } return (h % 256).toString(16).padStart(2, '0'); };
function draw(route, own, saved) {
  const app = {}, store = { 'cl-saved': JSON.stringify(saved || []), 'cl-trail': JSON.stringify([{ h: '#/case/1965/759', t: 'A page <opened> lately' }]) };
  let begun = 0;
  const w = { document: { getElementById: () => app, readyState: 'interactive', addEventListener() {} }, localStorage: { getItem: k => store[k] ?? null },
    addEventListener() {}, removeEventListener() {}, URL, URLSearchParams, lcRoute: () => route, lcRest: () => { begun++; } };
  w.window = w;
  if (own) w.lcOwn = { done: true, holds: own.replace(/^data\/(case|art)\/(\w+)\.js$/, (_, d, k) => d.toUpperCase() + '_S_' + k), addEventListener() {} };
  w.document.removeEventListener = () => {};
  vm.createContext(w);
  vm.runInContext('window.lcFirstPage = ' + pageOf, w);
  for (const f of ['data/article-preview.js', 'data/site-stats.js', ...(own ? [own] : []), 'app-first.js']) vm.runInContext(read(f), w, { filename: f });
  assert.equal(begun, 1, `${route}: the other scripts are not asked for`);
  return { html: app.innerHTML || '', F: w.LexFirst };
}
let r = draw('#/', null, ['hlr-14622']);
for (const x of ['id="bigsearch-input"', 'A page &lt;opened&gt; lately', 'Recently published articles', 'home-doctrines', 'journal-strip']) assert(r.html.includes(x), `home page: no ${x}`);
assert.equal(r.F.html, r.html);
assert(r.F.stop(), 'app.js does not find the first view');
r = draw('#/case/1965/759', `data/case/${shard('1965/759')}.js`);
assert(/<h1>Miranda v\. Arizona<\/h1>/.test(r.html) && r.html.includes('id="case-preview"'), 'case page');
r = draw('#/article/hlr-14622', `data/art/${shard('hlr-14622')}.js`, ['hlr-14622']);
assert(r.html.includes('id="art-preview"') && r.html.includes('★ Saved') && r.html.includes('id="cite-box"'), 'article page');
// an id the file does not have, and a page that is not one of the three, are app.js's to draw
r = draw('#/case/1965/0', `data/case/${shard('1965/0')}.js`);
assert(!r.html && !r.F.stop(), 'a case that is not there');
assert(!draw('#/topics').html, 'another page');
console.log(`first view: ${parts.length} parts, home, case and article drawn`);
