// Article writer (docs/app-writer-cite.js, docs/app-writer.js): Bluebook forms in footnotes, passages and pin pages from opinion
// text, and the draft store. Run: node tests/article-writer.cjs
const assert = require('node:assert/strict');
const store = new Map();
global.localStorage = {
  getItem: k => store.has(k) ? store.get(k) : null, setItem: (k, v) => store.set(k, String(v)), removeItem: k => store.delete(k),
  key: i => [...store.keys()][i], get length() { return store.size; }
};
global.window = { addEventListener() {} };
global.document = undefined;
require('../docs/app-writer-cite.js');
require('../docs/app-writer.js');
require('../docs/app-writer-check.js');
const W = window.LexWriterCite, T = window.LexWriter._test;

const src = {
  'c:mass': { k: 'c', id: '2006/05-1120', name: 'Massachusetts v. EPA', cite: '549 U.S. 497', year: 2007, short: 'Massachusetts' },
  'c:texas': { k: 'c', id: '2022/22-58', name: 'United States v. Texas', cite: '', docket: '22-58', date: '2023-06-23', year: 2023 },
  'a:young': { k: 'a', id: 'ndlr-4944', au: ['Ernest A. Young'], t: 'State Standing and Cooperative Federalism', v: 94, jn: 'Notre Dame L. Rev.', fp: 1893, y: 2019 },
  'a:huq1': { k: 'a', id: 'x1', au: ['Aziz Z. Huq'], t: 'Standing for the Structural Constitution', v: 99, jn: 'Va. L. Rev.', fp: 1435, y: 2013 },
  'a:huq2': { k: 'a', id: 'x2', au: ['Aziz Z. Huq'], t: "State Standing's Uncertain Stakes", v: 94, jn: 'Notre Dame L. Rev.', fp: '', y: 2019 },
  'a:three': { k: 'a', id: 'x3', au: ['A B', 'C D', 'E F'], t: 'Many Hands', v: 1, jn: 'Yale L.J.', fp: 5, y: 2000 }
};
const text = (items) => { const o = W.render(items, src); return items.map(c => [W.text(o[c.id].runs), o[c.id].form, o[c.id].warn]); };

// first citation in full; Id. in the next footnote when that note cites only the same source; Id. inside one footnote
let r = text([
  { id: 'a', fn: 1, s: 'c:mass', pin: '518', sig: 'See', cap: true },
  { id: 'b', fn: 2, s: 'c:mass', pin: '520', cap: true },
  { id: 'c', fn: 2, s: 'c:mass', pin: '521', sig: 'See also', cap: false },
  { id: 'd', fn: 3, s: 'a:young', pin: '1900', cap: true },
  { id: 'e', fn: 4, s: 'c:mass', pin: '538', cap: true, paren: '(Roberts, C.J., dissenting)' },
  { id: 'f', fn: 5, s: 'a:young', pin: '1902', sig: 'See', cap: true },
  { id: 'g', fn: 12, s: 'c:mass', pin: '540', cap: true }
]);
assert.equal(r[0][0], 'See Massachusetts v. EPA, 549 U.S. 497, 518 (2007)');
assert.equal(r[1][0], 'Id. at 520');
assert.equal(r[2][0], 'see also id. at 521');
assert.equal(r[3][0], 'Ernest A. Young, State Standing and Cooperative Federalism, 94 Notre Dame L. Rev. 1893, 1900 (2019)');
// cited within five footnotes: short form
assert.equal(r[4][0], 'Massachusetts, 549 U.S. at 538 (Roberts, C.J., dissenting)');
assert.equal(r[4][1], 'short');
assert.equal(r[5][0], 'See Young, supra note 3, at 1902');
// more than five footnotes since the case was last cited: the full citation again
assert.equal(r[6][0], 'Massachusetts v. EPA, 549 U.S. 497, 540 (2007)');

// the styles: case names and titles italic, journals in small caps, signals italic
const o = W.render([{ id: 'x', fn: 1, s: 'a:young', sig: 'See', cap: true }], src).x.runs;
assert.deepEqual(o.filter(x => x.i).map(x => x.t), ['See', 'State Standing and Cooperative Federalism']);
assert.deepEqual(o.filter(x => x.sc).map(x => x.t), ['Notre Dame L. Rev.']);
assert.equal(W.html(o), '<i>See</i> Ernest A. Young, <i>State Standing and Cooperative Federalism</i>, 94 <span class="sc">Notre Dame L. Rev.</span> 1893 (2019)');

// Id. is not used when the previous footnote cites two sources
r = text([{ id: 'a', fn: 1, s: 'c:mass', cap: true }, { id: 'b', fn: 1, s: 'a:young', cap: false }, { id: 'c', fn: 2, s: 'a:young', pin: '5', cap: true }]);
assert.equal(r[2][1], 'supra');
// slip opinion, then its short form; the short name skips "United States"
r = text([{ id: 'a', fn: 1, s: 'c:texas', pin: '5', cap: true }, { id: 'b', fn: 2, s: 'c:mass', cap: true }, { id: 'c', fn: 3, s: 'c:texas', pin: '7', cap: true }]);
assert.equal(r[0][0], 'United States v. Texas, No. 22-58, slip op. at 5 (U.S. June 23, 2023)');
assert.equal(r[2][0], 'Texas, slip op. at 7');
assert.equal(W.caseShort('United States v. Texas'), 'Texas');
assert.equal(W.caseShort('Lujan v. Defenders of Wildlife'), 'Lujan');
// two works by one author: supra carries the title; a missing first page is flagged; three authors become et al.
r = text([{ id: 'a', fn: 1, s: 'a:huq1', cap: true }, { id: 'b', fn: 2, s: 'a:huq2', cap: true }, { id: 'c', fn: 3, s: 'a:huq1', pin: '1440', cap: true }, { id: 'd', fn: 4, s: 'a:three', cap: true }]);
assert.equal(r[2][0], 'Huq, Standing for the Structural Constitution, supra note 1, at 1440');
assert.deepEqual(r[1][2], ['first-page']);
assert.match(r[1][0], /94 Notre Dame L\. Rev\. ___ \(2019\)/);
assert.equal(r[3][0], 'A B et al., Many Hands, 1 Yale L.J. 5 (2000)');
assert.equal(W.plain(src['c:mass'], '518'), 'Massachusetts v. EPA, 549 U.S. 497, 518 (2007)');

// parentheticals from the opinion record
assert.equal(W.opinionParen('Chief Justice Roberts', 'dissent'), '(Roberts, C.J., dissenting)');
assert.equal(W.opinionParen('Mr. Justice Holmes', 'dissent'), '(Holmes, J., dissenting)');
assert.equal(W.opinionParen('Justice Kennedy', 'concurrence'), '(Kennedy, J., concurring)');
assert.equal(W.opinionParen('Justice Stevens', 'majority'), '');

// passages: sentences with their U.S. Reports page, a page turning inside a sentence, abbreviations not split
const op = { first: 517, ops: [{ k: 'majority', a: 'Justice Stevens', p: [
  ['Well before the creation of the modern administrative state, we recognized that States are not normal litigants for the purposes of invoking federal jurisdiction. See Georgia v. Tennessee Copper Co., 206 U.S. 230 (1907).', [[0, 518]]],
  ['Given that procedural right and Massachusetts\u2019 stake in protecting its quasi-sovereign interests, the Commonwealth is entitled to special solicitude in our standing analysis.', [[60, 520]]]
] }, { k: 'dissent', a: 'Chief Justice Roberts', p: [['A claim of parens patriae standing is distinct from an allegation of direct injury.', [[0, 538]]]] }] };
const S = T.sentences(op);
assert.equal(S[0].pg, 518);
assert.ok(S.some(s => s.t.startsWith('See Georgia v. Tennessee Copper Co., 206 U.S. 230')));   // "v." and "Co." do not end a sentence
const sol = S.find(s => s.t.includes('special solicitude'));
assert.equal(sol.pg, 518);
assert.equal(T.pinFor(sol, 0, sol.t.length), '518-20');
assert.equal(T.pinFor(sol, 70, sol.t.length), '520');
const P = T.passages(op, 'special solicitude', 3);
assert.ok(P[0].t.includes('special solicitude'));
assert.equal(T.passages(op, 'parens patriae', 3)[0].k, 'dissent');

// the draft store: a new draft is listed; a deleted one is gone from the list and from storage
const d = T.newDraft('A Note');
assert.equal(T.listDrafts()[0].t, 'A Note');
assert.equal(T.loadDraft(d.id).title, 'A Note');
T.removeDraft(d.id);
assert.equal(T.listDrafts().length, 0);
assert.equal(store.has('cl-draft:' + d.id), false);
// journal names in Bluebook form (T13): the site's table first, then the hand list, then words and spacing (rule 6.1(a))
const J = (id, n, ab) => W.journal(id, n, ab).jn;
assert.equal(J('hlr', 'Harvard Law Review', 'Harv. L. Rev.'), 'Harv. L. Rev.');
assert.equal(J('pajcl', 'University of Pennsylvania Journal of Constitutional Law'), 'U. Pa. J. Const. L.');
assert.equal(J('x-bulrev', 'B.U.L. Rev.'), 'B.U. L. Rev.');
assert.equal(J('x-cathulrev', 'Cath. U.L. Rev.'), 'Cath. U. L. Rev.');
assert.equal(J('x-geowashlrev', 'Geo. Wash. L.Rev.'), 'Geo. Wash. L. Rev.');
assert.equal(J('x-hastingslj', 'Hastings law journal'), 'Hastings L.J.');
assert.equal(J('x-amjlegalhist', 'The American Journal of Legal History'), 'Am. J. Legal Hist.');
assert.equal(J('x-lawsocrev', 'Law &amp; Society Review'), "Law & Soc'y Rev.");
assert.equal(W.journal('x-arizlrev', 'The William & Mary Law School Scholarship Repository (William & Mary)').warn, 'journal');

// the check: pin ranges, pins outside the case, quotations before a marker
const K = window.LexWriterCheck._test;
assert.deepEqual(K.pinPages('560-61'), [560, 561]);
assert.deepEqual(K.pinPages('518–519'), [518, 519]);
assert.equal(K.pinPages('slip op. at 5'), null);
const V = K.volumes({ n: [['a', 'A v. B', '549 U.S. 497', 2007], ['b', 'C v. D', '549 U.S. 561', 2007], ['c', 'E v. F', '549 U.S. 1', 2006]] });
assert.deepEqual(V.get('549'), [1, 497, 561]);
assert.equal(K.pinOutside('549 U.S. 497', '518', V), '');
assert.equal(K.pinOutside('549 U.S. 497', '561', V), '');   // the next case may begin on the page this one ends
assert.match(K.pinOutside('549 U.S. 497', '570', V), /past where the case ends/);
assert.match(K.pinOutside('549 U.S. 497', '490', V), /before the case begins/);
assert.equal(K.quotesBefore('States are, as the Court put it, \u201cnot normal litigants.\u201d'), 'not normal litigants.');
assert.equal(K.quotesBefore('No quotation here.'), '');
console.log('article-writer: ok');
