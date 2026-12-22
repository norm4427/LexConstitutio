// Cross-check the built data against the original directional footnote shards.
const assert = require('node:assert/strict');
global.window = {};
require('../site-data/articles/articles.js');
require('../docs/data/ft-index.js');
for (const era of window.FT_INDEX.art) require('../docs/data/ft/art-' + era + '.js');
require('../docs/data/scholar-trends.js');
require('../docs/app-scholar-trends.js');
const d = window.SCHOLAR_TRENDS;
const byId = new Map(window.CL_DATA.articles.map(a => [a.id, a]));
const eligible = a => a && a.y && !a.rv && !a.cx;
const counts = new Map(), full = new Map();
const add = (m, y) => m.set(y, (m.get(y) || 0) + 1);
const edges = new Set();
for (const [id, r] of Object.entries(window.FT_ART)) {
  const a = byId.get(id);
  if (!eligible(a) || !('n' in r)) continue;
  add(full, a.y);
  for (const [target] of r.a || []) {
    const b = byId.get(target);
    if (!eligible(b) || b.y > a.y || a === b) continue;
    edges.add(id + '>' + target);
    add(counts, a.y);
  }
}
assert.equal(full.size, d.annual.length);
for (const [y, n, total] of d.annual) {
  assert.equal(n, full.get(y));
  assert.equal(total, counts.get(y) || 0);
}
let prevGain = Infinity;
const seen = new Set();
for (const [t, earlier, later] of d.rising) {
  const years = d.links[t].map(i => byId.get(d.ids[i]).y);
  assert.equal(earlier, years.filter(y => y >= d.end-5 && y <= d.end-3).length);
  assert.equal(later, years.filter(y => y >= d.end-2 && y <= d.end).length);
  const gain = later * d.periods[0] - earlier * d.periods[1];
  assert(gain <= prevGain && gain > 0 && later >= 5 && byId.get(d.ids[t]).y < d.end-5);
  assert(!seen.has(t));
  seen.add(t);
  prevGain = gain;
}
for (const [t, list] of Object.entries(d.links)) {
  for (const s of list) assert(edges.delete(d.ids[s] + '>' + d.ids[t]));
}
assert.equal(edges.size, 0);
const el = { querySelector: () => null };
const ctx = {
  byId, normName: n => n.toLowerCase().replace(/[.,]/g, '').replace(/\s+/g, ' ').trim(),
  esc: String, fmt: String, hashFor: (_, p) => '#/impact?' + new URLSearchParams(p),
  articleHref: a => '#/article/' + a.id, authorHref: n => '#/author/' + encodeURIComponent(n),
  pager: () => '', bindPager: () => {}
};
function render(query) {
  window.LexScholarTrends(el, d, new URLSearchParams(query), ctx);
  return el.innerHTML;
}
assert(render('').includes(d.ids[d.rising[0][0]]));
assert(render('tab=years').includes('texts analyzed'));
assert(render('paper=' + d.ids[d.rising[0][0]]).includes('citing article'));
const links = render('tab=scholars');
assert.equal((links.match(/<details>/g) || []).length, 25);
const id = links.match(/scholar=(A\d+)/)[1];
assert(render('scholar=' + id).includes('Cited by'));
assert(render('scholar=invalid').includes('No cross-author links'));
console.log('Passed all years, links and ranking checks plus article and scholar views.');
