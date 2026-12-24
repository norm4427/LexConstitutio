/* Elements & standards (#/elements, data/elements.js, scripts/build_elements.py) and the "Also see" links between the site's
   lists of subjects (data/subject-links.js, scripts/build_subject_links.py). Run: node tests/elements.cjs */
'use strict';
const fs = require('fs'), path = require('path'), assert = require('assert/strict');
const D = path.join(__dirname, '..', 'docs', 'data');
global.window = global;
for (const f of ['elements', 'subject-links', 'doctrines']) (0, eval)(fs.readFileSync(path.join(D, f + '.js'), 'utf8'));

const E = window.ELEMENTS, ids = Object.keys(E.t), doctrines = new Set(window.DOCTRINES.d.map(d => d.id));
assert.deepEqual(E.groups.flatMap(g => g[1]).sort(), ids.slice().sort(), 'every test is in one group');
let n = 0;
for (const [id, t] of Object.entries(E.t)) {
  assert(t.n && t.x && t.w && t.e.length > 0, id + ' is incomplete');
  for (const d of t.d) assert(doctrines.has(d) && E.d[d], `${id}: no doctrine ${d}`);
  for (const [name, Q] of t.e) {
    n++;
    assert(name && Q.length, `${id}: ${name}`);
    for (const q of Q) assert( E.cases[q[0]] && q[1] === 'court' && q[3].length > 15 && q[7] === 'opinion', `${id}: ${name}`);
  }
}

const S = window.SUBJECT_LINKS;
let links = 0;
const subs = JSON.parse(/"subs":({[^}]*})/.exec(fs.readFileSync(path.join(D, 'scotus-first.js'), 'utf8'))[1]);
for (const [key, rows] of Object.entries(S.d)) {
  assert.equal(new Set(rows.map(r => r[1])).size, rows.length, key + ' lists a page twice');
  for (const [kind, href, label] of rows) {
    links++;
    assert(S.n[kind] && label && href.startsWith('#/'), `${key}: ${href}`);
    if (kind === 'doctrine') assert(doctrines.has(href.split('/')[2]), href);
    if (kind === 'elements') assert(E.t[href.split('/')[2]], href);
    if (kind === 'tag') assert(subs[decodeURIComponent(href.split('?sub=')[1])], href + ' lists no cases');
    if (kind === 'issue') assert(/^#\/issue\/i\d+$/.test(href), href);
  }
}
const has = (key, href) => (S.d[key] || []).some(r => r[1] === href);
assert(has('doctrine:standing', '#/elements/standing'));
assert(has('corner:marriage-family', '#/doctrines/substantive-due-process'));

// the box itself
global.LexCore = { esc: s => String(s) };
require('../docs/app-also.js');
assert.equal(window.LexAlso.html(S, 'doctrine:no-such-thing'), '');
assert(window.LexAlso.html(S, 'doctrine:standing').includes('#/elements/standing'));
console.log(`elements: ${ids.length} tests, ${n} elements; also see: ${links} links on ${Object.keys(S.d).length} subjects`);
