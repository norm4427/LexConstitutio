// Research projects (docs/app-projects.js): tag rules, tags stored per item and on highlights, and the backup check.
// Run: node tests/research-projects.cjs
const assert = require('node:assert/strict');
const store = new Map();
global.localStorage = {
  getItem: k => store.has(k) ? store.get(k) : null, setItem: (k, v) => store.set(k, String(v)), removeItem: k => store.delete(k),
  key: i => [...store.keys()][i], get length() { return store.size; }
};
global.document = {};
global.window = { addEventListener() {} };
global.location = { origin: 'https://example.org', pathname: '/' };
require('../docs/app-projects.js');
const P = window.LexProjects, { validate, parseTags } = P._test;

// tag rules match the highlight tags (app-annot.js): lower case, trimmed, unique, 30 characters, 8 per item
assert.deepEqual(parseTags(' Standing,  for the PAPER ,standing,, '), ['standing', 'for the paper']);
assert.equal(parseTags('x'.repeat(40))[0].length, 30);
assert.equal(parseTags('a,b,c,d,e,f,g,h,i,j').length, 8);
assert.deepEqual(parseTags(['A', 'a ', 'b']), ['a', 'b']);

// tags on a saved item live in cl-tags; tags on a highlight live on the highlight
assert.ok(P.tags.set('articles', 'art-1', 'Standing, Article III'));
assert.deepEqual(P.tags.get('articles', 'art-1'), ['standing', 'article iii']);
assert.deepEqual(JSON.parse(store.get('cl-tags')).of['articles:art-1'], ['standing', 'article iii']);
P.tags.set('articles', 'art-1', '');
assert.equal(JSON.parse(store.get('cl-tags')).of['articles:art-1'], undefined);
store.set('cl-hl:book:story', JSON.stringify([{ id: 'h1', t: 'Quoted text', ch: '3', p1: 4 }]));
assert.ok(P.tags.set('highlights', 'book:story|h1', 'commerce'));
assert.deepEqual(JSON.parse(store.get('cl-hl:book:story'))[0].tags, ['commerce']);
assert.equal(P.tags.set('highlights', 'book:story|missing', 'x'), false);

// the backup check: a good file passes; links must stay inside the site; tag keys and sizes are checked
const good = () => ({
  lexconstitutio: 'research', v: 1, saved: [], searches: [], books: [], notes: [],
  folders: { names: [], of: {}, projects: [{ id: 'p1', name: 'Paper', memo: '', outline: '', folders: [], articles: [], searches: [], notes: [], books: [],
    quotes: [{ t: 'A passage', c: 'Story, Commentaries', h: '#/library/book/story/3?p=4', at: 1 }] }] },
  tags: { 'folders:Paper': ['draft'], 'quotes:p1|1': ['key'] }
});
validate(good());
const bad = [
  d => { d.folders.projects[0].quotes[0].h = 'javascript:alert(1)'; },
  d => { d.folders.projects[0].quotes[0].t = 5; },
  d => { d.folders.projects[0].outline = {}; },
  d => { d.tags = { 'evil:x': ['a'] }; },
  d => { d.tags = { 'folders:x': ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i'] }; },
  d => { d.tags = { 'folders:x': ['y'.repeat(31)] }; },
  d => { d.tags = []; }
];
for (const f of bad) { const d = good(); f(d); assert.throws(() => validate(d), /valid Lex Constitutio research backup/); }
const old = good(); delete old.tags; delete old.folders.projects[0].quotes; delete old.folders.projects[0].outline; validate(old);
console.log('research-projects: ok');
