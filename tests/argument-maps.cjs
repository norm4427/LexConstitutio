// Run with node tests/argument-maps.cjs. Renders the Argument map tab (#/doctrines/<id>?by=arguments) against the
// shipped data/argument-maps/ and checks what a reader relies on: every argument, side and quotation shows, every
// "Answers" / "Answered by" button points at an argument that is on the page, every claim carries the AI label,
// nothing prints "undefined", and the tab list in app-doctrines.js matches the data.
const assert = require('node:assert/strict');
const fs = require('node:fs');
global.window = global;
global.location = { hash: '' };
global.matchMedia = () => ({ matches: true });
require('../docs/data/doctrines.js');
require('../docs/data/doctrine-paths/index.js');
const nodes = {};
const node = id => nodes[id] || (nodes[id] = { id, innerHTML: '', querySelector: () => null, querySelectorAll: () => [], addEventListener() {} });
global.document = { getElementById: node };
const app = node('app');
global.LexCore = {
  app, esc: s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'),
  fmt: String, articleList: () => [],
  hashFor: (path, p) => '#/' + path + (p && Object.keys(p).length ? '?' + new URLSearchParams(p) : ''),
  loadData: async (file, name) => { if (!global[name]) require('../docs/data/' + file + '.js'); return global[name]; },
  withData: (specs, fn) => fn(...specs.map(([, name]) => global[name])),
};
require('../docs/app-doctrines.js');

const src = fs.readFileSync(__dirname + '/../docs/app-doctrines.js', 'utf8');
const listed = new Set([...src.match(/const ARGMAPS = new Set\(\[([^\]]*)\]\)/)[1].matchAll(/'([a-z0-9-]+)'/g)].map(m => m[1]));
const shipped = fs.readdirSync(__dirname + '/../docs/data/argument-maps').map(f => f.replace(/\.js$/, ''));
assert.deepEqual([...listed].sort(), shipped.sort(), 'ARGMAPS in app-doctrines.js matches the data');

const tick = () => new Promise(r => setTimeout(r, 0));
async function run() {
  let maps = 0, args = 0, quotes = 0, links = 0;
  for (const did of shipped) {
    location.hash = `#/doctrines/${did}?by=arguments`;
    LexDoctrines.view(did, new URLSearchParams('by=arguments'));
    assert.match(app.innerHTML, /Argument map<\/a>/, `${did}: the tab is offered`);
    await tick(); await tick();
    const ms = global['ARGMAP_' + did.replace(/-/g, '_')].maps;
    const html = node('dc-body').innerHTML;
    assert.ok(!/undefined|\bnull\b|NaN/.test(html.replace(/data-[a-z]+="[^"]*"/g, '')), `${did}: nothing prints undefined`);
    const ids = new Set([...html.matchAll(/ id="([^"]+)"/g)].map(m => m[1]));
    for (const m of ms) {
      maps++;
      assert.ok(html.includes(`id="am-${m.id}"`), `${did}/${m.id}: map rendered`);
      for (const s of m.sides) {
        assert.ok(s.args.length, `${did}/${m.id}/${s.id}: side has arguments`);
        for (const a of s.args) {
          args++; quotes += a.q.length;
          assert.ok(a.q.length, `${did}/${m.id}/${a.id}: at least one checked quotation`);
          assert.ok(ids.has(`am-${m.id}-${a.id}`), `${did}/${m.id}/${a.id}: card rendered`);
          for (const q of a.q) assert.ok(html.includes('“' + LexCore.esc(q[3]) + '”'), `${did}/${m.id}/${a.id}: quotation shown`);
        }
      }
      if (m.later && m.later[0]) assert.ok(html.includes(`step=${m.later[0]}`), `${did}/${m.id}: links to the evolution step`);
    }
    for (const t of html.matchAll(/data-to="([^"]+)"/g)) { links++; assert.ok(ids.has(t[1]), `${did}: jump target ${t[1]} exists`); }
    const claims = html.match(/<p class="am-claim">/g) || [];
    const labelled = html.match(/<p class="am-claim">[^<]*<span class="dc-ai"/g) || [];
    assert.equal(labelled.length, claims.length, `${did}: every claim carries the AI label`);
  }
  console.log(`ok: ${maps} maps, ${args} arguments, ${quotes} quotations, ${links} answer links`);
}
run().catch(e => { console.error(e); process.exit(1); });
