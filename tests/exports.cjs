const assert = require('node:assert/strict');
global.document = {};
global.window = { addEventListener() {}, CL_DATA: { journals: [{ id: 'j', name: 'Journal' }] } };
global.location = { origin: 'https://example.org', pathname: '/' };
require('../docs/app-research.js');
const { caseFile, _test: { articleCSL, inFolder } } = window.LexResearch;
const a = { id: 'a', j: 'j', t: 'Title', a: ['A. Author'], y: '2001', fp: 100, lp: 115, doi: '10.1000/test' }, b = { id: 'b' };
for (const [folder, expected] of [['*', [a,b]], ['', [b]], ['x', [a]], ['empty', []]]) {
  assert.deepEqual(inFolder([a,b], { a:'x' }, folder), expected);
}
const [article] = articleCSL([a]);
assert.equal(article['container-title'], 'Journal');
assert.equal(article.page, '100-115');
assert.equal(article.DOI, a.doi);
assert.deepEqual(article.author, [{ literal: 'A. Author' }]);
assert.deepEqual(article.issued, { 'date-parts': [[2001]] });
const cases = [{ h: 'Chapter' }, { c: 'a', n: 'A & B', y: 2000, cit: '12 U.S. 34', note: 'private' },
  { c: 'b', n: 'Second', cit: 'Pending' }];
const csl = JSON.parse(caseFile(cases, 'csl'));
assert.deepEqual(csl.map(x => x.title), ['A & B', 'Second']);
assert.equal(csl[0].volume, '12');
assert.equal(csl[0].page, '34');
assert.equal(csl[1].issued, undefined);
assert.equal(csl[1].note, 'Pending');
assert.equal(caseFile(cases, 'ris').match(/TY  - CASE/g).length, 2);
assert.match(caseFile(cases, 'bib'), /A \\& B/);
for (const fmt of ['csl','bib','ris']) assert.doesNotMatch(caseFile(cases, fmt), /private|Chapter/);
