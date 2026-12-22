// The site's menu list (docs/site-menu.js): every address opens a page app.js knows, and nothing is listed twice.
const fs = require('fs'), path = require('path'), assert = require('assert');
global.window = {};
require(path.join(__dirname, '../docs/site-menu.js'));
const M = window.LexMenu, app = fs.readFileSync(path.join(__dirname, '../docs/app.js'), 'utf8');
const routes = new Set([...app.matchAll(/case '([a-z-]+)':/g)].map(m => m[1]));
const pages = M.all().map(x => x.page);
for (const p of pages) {
  assert(p[3] && p[3].length < 70, `${p[2]}: needs a short description`);
  assert(routes.has(/^#\/([a-z-]+)/.exec(p[1])[1]), `${p[1]}: app.js has no such page`);
}
assert.equal(new Set(pages.map(p => p[1])).size, pages.length, 'an address is listed twice');
for (const s of M.SECTIONS) {
  const items = s.menu.filter(m => m !== '-').map(m => [].concat(m)[0]);
  assert(items.length <= 7, `${s.label}: the dropdown has over seven items`);
  for (const id of items) assert(s.groups.some(g => g.pages.some(p => p[0] === id)), `${s.label}: no page ${id}`);
  const ids = s.groups.flatMap(g => g.pages.map(p => p[0]));
  assert.equal(new Set(ids).size, ids.length, `${s.label}: an id is listed twice`);
  for (const g of s.groups) assert(g.pages.length <= 6, `${s.label} > ${g.label}: over six pages, split the group`);
  for (const g of s.groups) for (const p of g.pages) {
    assert.equal(M.pageAt(s.key, p[1]), p, `${p[1]}: opens as another page`);
    assert(M.tabs(s.key, p[0]).includes('aria-current'), `${p[2]}: no current tab`);
  }
}
assert.equal(M.pageAt('code', '#/code/42/1983')[0], 'usc');
assert.equal(M.pageAt('code', '#/code/ca/pen')[0], 'state');
assert.equal(M.menuAt('scotus', '#/petitions')[0], 'docket');
assert.equal(M.find('cert', true)[0].page[0], 'petitions');
// every tab an app file asks for by name exists
const key = { scotusTabs: 'scotus', courtSwitch: 'scotus', cornerTabs: 'corner', learnTabs: 'quiz', articleTabs: 'search', toolTabs: 'tools' };
for (const f of fs.readdirSync(path.join(__dirname, '../docs')).filter(f => /^app.*\.js$/.test(f)))
  for (const [, fn, id] of fs.readFileSync(path.join(__dirname, '../docs', f), 'utf8').matchAll(/(\w+)(?:\?\.)?\('([a-z-]+)'/g))
    if (key[fn]) assert(M.SECTIONS.find(s => s.key === key[fn]).groups.some(g => g.pages.some(p => p[0] === id)), `${f}: ${fn}('${id}') is not in the menu`);
console.log(`site menu: ${pages.length} pages in ${M.SECTIONS.length} sections`);
