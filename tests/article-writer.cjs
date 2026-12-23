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
require('../docs/app-writer-sources.js');
require('../docs/app-writer-tools.js');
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

// state decisions: the court in the parenthetical unless the reporter names it; a public domain cite has no parenthetical and pins to a paragraph
const S2 = { t: { k: 'c', id: 'txcr/2014/1', ct: 'Tex. Crim. App.', name: 'State v. Villarreal', cite: '475 S.W.3d 784', year: '2014', short: 'Villarreal' },
  n: { k: 'c', id: 'nc/1997/1', ct: 'N.C.', nc: 1, name: 'Leandro v. State', cite: '346 N.C. 336', year: '1997' }, m: { k: 'c', id: 'me/1999/1', ct: 'Me.', pd: 1, name: 'Beck v. Beck', cite: '1999 ME 110', year: '1999', short: 'Beck' } };
r = Object.values(W.render([{ id: 1, fn: 1, s: 't', pin: '790', cap: true }, { id: 2, fn: 2, s: 'n', cap: true }, { id: 3, fn: 3, s: 'm', pin: '6', cap: true }, { id: 4, fn: 4, s: 't', pin: '791', cap: true }, { id: 5, fn: 5, s: 'm', pin: '7-8', cap: true }], S2)).map(x => W.text(x.runs));
assert.deepEqual(r, ['State v. Villarreal, 475 S.W.3d 784, 790 (Tex. Crim. App. 2014)', 'Leandro v. State, 346 N.C. 336 (1997)', 'Beck v. Beck, 1999 ME 110, ¶ 6', 'Villarreal, 475 S.W.3d at 791', 'Beck, 1999 ME 110, ¶¶ 7-8']);
const WS = window.LexWriterSources;
assert.equal(WS.href(S2.t), '#/state-court/txcr/2014/1');
assert.equal(WS.href({ k: 'c', id: 'ca9/2013/2', ct: '9th Cir.' }), '#/circuit/ca9/2013/2');
assert(WS.isState({ k: 'c', id: 'caapp/2001/3', ct: 'Cal. Ct. App.' }) && !WS.isState({ k: 'c', id: 'cadc/2001/3', ct: 'D.C. Cir.' }));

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
assert.deepEqual(K.unfooted([{ t: 'He wrote “' }, { t: 'the power to tax involves the power to destroy the thing.” Then more.' }]), ['the power to tax involves the power to destroy the thing.']);
assert.deepEqual(K.unfooted([{ t: 'He wrote “the power to tax involves the power to destroy the thing.”' }, { fn: 1 }]), []);
assert.deepEqual(K.badLaw({ pairs: [{ o: ['a', 'A', '1 U.S. 1', 1900], g: ['b', 'B v. C', '2 U.S. 2', 1950], p: 1 }], rep: [] }).get('a'), { k: 'Overruled in part', by: [['B v. C', 1950]] });

// statutes, regulations, the Constitution, books and web pages: the citation as typed, and its forms in footnotes
const Q = window.LexWriterSources, ty = q => { const r = Q.typed(q); return r && [W.plain(Object.assign({ y: 2026 }, r.x), r.pin), r.x.id]; };
assert.deepEqual(ty('42 usc 1983(b)'), ['42 U.S.C. § 1983(b)', '42/1983']);
assert.deepEqual(ty('42 U.S.C. § 2000e-5(b)(1)'), ['42 U.S.C. § 2000e-5(b)(1)', '42/2000e-5']);
assert.deepEqual(ty('29 CFR 1910.1'), ['29 C.F.R. § 1910.1 (2026)', '29/1910.1']);
assert.deepEqual(ty('40 C.F.R. pt. 52'), ['40 C.F.R. pt. 52 (2026)', '40/52']);
assert.deepEqual(ty('U.S. Const. art. I, § 8, cl. 3'), ['U.S. Const. art. I, § 8, cl. 3', 'a1s8c3']);
assert.deepEqual(ty('Fourteenth Amendment, section 1'), ['U.S. Const. amend. XIV, § 1', 'am14s1']);
assert.deepEqual(ty('4th amendment'), ['U.S. Const. amend. IV', 'am4']);
assert.deepEqual(ty('amend. V'), ['U.S. Const. amend. V', 'am5']);
// state constitutions, with the names and abbreviations of docs/app-const-search.js
window.LexConst = (() => { const src = require('fs').readFileSync(require('path').join(__dirname, '../docs/app-const-search.js'), 'utf8'), get = n => new Function('return ' + src.match(new RegExp(`const ${n} = (\\{[\\s\\S]*?\\});`))[1])(); return { STATES: get('STATES'), BB: get('BB') }; })();
for (const [q, want, id] of [['Tex. Const. art. I, § 23', 'Tex. Const. art. I, § 23', 'tx/I-23'], ['texas constitution article 1 section 3a', 'Tex. Const. art. I, § 3a', 'tx/I-3a'], ['Miss. Const. art. 4, § 94', 'Miss. Const. art. 4, § 94', 'ms/IV-94'],
  ['W. Va. Const. art. III, § 5', 'W. Va. Const. art. III, § 5', 'wv/III-5'], ['Kentucky Constitution § 26A', 'Ky. Const. § 26A', 'ky/26A'], ['Ohio Const. art. I, § 4', 'Ohio Const. art. I, § 4', 'oh/I-4'], ['N.Y. Const. art. VIII, § 7-a', 'N.Y. Const. art. VIII, § 7-a', 'ny/VIII-7-a']])
  assert.deepEqual(ty(q), [want, id], q);
assert.equal(Q.typed('Texas constitution bear arms'), null); assert.equal(Q.typed('art. I, § 8').x.id, 'a1s8');
for (const q of ['state standing', 'first amendment retaliation', 'amendment process', 'article writer', '549 U.S. 497', 'thirty amendment']) assert.equal(Q.typed(q), null, q);
Object.assign(src, {
  's:1983': { k: 's', tt: '42', s: '1983', nm: 'Civil Rights Act of 1871' }, 'r:x': { k: 'r', tt: '29', s: '1910.1', y: 2026 }, 'u:c': { k: 'u', loc: 'art. I, § 8, cl. 3' },
  'b:amar': { k: 'b', au: ['Akhil Reed Amar'], t: 'America’s Constitution: A Biography', y: '2005' }, 'b:story': { k: 'b', au: ['Joseph Story'], t: 'Commentaries', vol: '1', ed: '2d ed.', y: '1851' },
  'w:p': { k: 'w', au: ['Amy Howe'], t: 'Court Hears Argument', site: 'SCOTUSblog', d: 'Dec. 5, 2026', url: 'https://example.org/x' }, 'w:q': { k: 'w', au: [], t: 'About', site: 'Court', url: 'https://example.org/a', seen: 'Dec. 22, 2026' },
  'o:h': { k: 'o', full: 'H.R. Rep. No. 88-914, pt. 1 (1963)', short: 'H.R. Rep. No. 88-914' }, 'c:hassan': { k: 'c', ct: '3d Cir.', name: 'Hassan v. City of New York', cite: '804 F.3d 277', year: '2015', short: 'Hassan' }
});
r = text([
  { id: 'a', fn: 1, s: 's:1983', cap: true }, { id: 'b', fn: 2, s: 's:1983', cap: true, dot: true }, { id: 'c', fn: 3, s: 's:1983', pin: 'b', cap: true }, { id: 'd', fn: 4, s: 'b:amar', pin: '112', cap: true },
  { id: 'e', fn: 5, s: 's:1983', cap: true }, { id: 'f', fn: 6, s: 'b:amar', pin: '115', cap: true }, { id: 'g', fn: 7, s: 'r:x', cap: true }, { id: 'h', fn: 8, s: 'u:c', cap: true }, { id: 'i', fn: 9, s: 'r:x', cap: true },
  { id: 'j', fn: 10, s: 'u:c', cap: true }, { id: 'k', fn: 11, s: 'w:p', cap: true }, { id: 'l', fn: 12, s: 'w:q', cap: true }, { id: 'm', fn: 13, s: 'w:p', cap: true }, { id: 'n', fn: 14, s: 'w:q', cap: true }, { id: 'o', fn: 15, s: 'o:h', pin: '20', cap: true },
  { id: 'p', fn: 16, s: 'c:hassan', pin: '290', cap: true }, { id: 'q', fn: 17, s: 'o:h', pin: '21', cap: true }, { id: 'r', fn: 18, s: 'c:hassan', pin: '291', cap: true }, { id: 's', fn: 19, s: 'b:story', pin: '§ 5', cap: true }
]).map(x => x[0]);
assert.deepEqual(r, ['Civil Rights Act of 1871, 42 U.S.C. § 1983', 'Id', 'Id. § 1983(b)', 'Akhil Reed Amar, America’s Constitution: A Biography 112 (2005)', '42 U.S.C. § 1983', 'Amar, supra note 4, at 115',
  '29 C.F.R. § 1910.1 (2026)', 'U.S. Const. art. I, § 8, cl. 3', '29 C.F.R. § 1910.1', 'U.S. Const. art. I, § 8, cl. 3', 'Amy Howe, Court Hears Argument, SCOTUSblog (Dec. 5, 2026), https://example.org/x',
  'About, Court, https://example.org/a (last visited Dec. 22, 2026)', 'Howe, supra note 11', 'About, supra note 12', 'H.R. Rep. No. 88-914, pt. 1, at 20 (1963)', 'Hassan v. City of New York, 804 F.3d 277, 290 (3d Cir. 2015)',
  'H.R. Rep. No. 88-914, supra note 15, at 21', 'Hassan, 804 F.3d at 291', '1 Joseph Story, Commentaries § 5 (2d ed. 1851)']);
assert.equal(W.opinionParen('Chief Justice ROBERTS, dissenting', 'dissent'), '(Roberts, C.J., dissenting)');
assert.equal(W.authorName('Justice ALITOdelivered the opinion of the Court'), 'Justice Alito');
assert.equal(W.authorName("Justice O'CONNOR, with whom Justice KENNEDY joins, concurring"), "Justice O'Connor");
assert.equal(W.authorName('Mr. Justice McReynolds'), 'Justice McReynolds');

// tools: find, the sentence at the cursor, ranking of supporting sentences, notes to yourself, the table of authorities
const X = window.LexWriterTools._test;
assert.deepEqual(X.locate('The State and the state’s law', "state's", {}), [[18, 25]]);
assert.deepEqual(X.locate('states state', 'state', { whole: true }), [[7, 12]]);
assert.deepEqual(X.locate('a.b axb', 'a.b', {}), [[0, 3]]);
const para = 'First point made in Doe v. Roe. Second point about the U.S. Navy follows.￼ Third.';
assert.equal(X.sentenceAt(para, 40).t, 'Second point about the U.S. Navy follows.');
assert.equal(para.slice(0, X.sentenceAt(para, 40).b).endsWith('follows.'), true);
const rk = X.rank('A plaintiff must show a concrete injury traceable to the defendant.', [{ t: 'The weather was fine that day in the capital.', k: 'majority' }, { t: 'The plaintiff must have suffered an injury that is concrete and fairly traceable to the defendant.', k: 'majority' }]);
assert.equal(rk.length, 1); assert.match(rk[0].t, /traceable/);
assert.deepEqual(X.selfNotes('a [[check date]] b [[x]]'), ['check date', 'x']);
const TA = X.authorities([{ s: 'c:mass', fn: 1 }, { s: 's:1983', fn: 2 }, { s: 'c:mass', fn: 4 }, { s: 'b:amar', fn: 3 }, { s: 'u:c', fn: 3 }], Object.assign({}, src, { 'u:c': Object.assign({ id: 'a1s8c3' }, src['u:c']) }));
assert.deepEqual(TA.map(g => [g[0], g[1].map(a => [a.t, a.n])]), [['Cases', [['Massachusetts v. EPA, 549 U.S. 497 (2007)', [1, 4]]]], ['Constitutional provisions', [['U.S. Const. art. I, § 8, cl. 3', [3]]]],
  ['Statutes', [['Civil Rights Act of 1871, 42 U.S.C. § 1983', [2]]]], ['Books', [['Akhil Reed Amar, America’s Constitution: A Biography (2005)', [3]]]]]);
// pages: another reporter's numbers are left out, and a text paged by another reporter than the cite gives no pages
const mixed = { cite: '570 U.S. 744', first: 744, ops: [{ k: 'majority', p: [['x', [[0, '749'], [5, '2683'], [9, '750']]]] }] };
assert.deepEqual(T.fitPages(mixed, '570 U.S. 744').ops[0].p[0][1], [[0, '749'], [9, '750']]);
assert.equal(mixed.ops[0].p[0][1].length, 3);
const sct = T.fitPages({ cite: '136 S. Ct. 1540', first: 1540, ops: [{ k: 'majority', p: [['A sentence that is long enough to count here.', [[0, '1547']]]] }] }, '578 U.S. 330');
assert.equal(T.sentences(sct)[0].pg, null);
// state codes and federal rules: the name in small caps, the year in the first citation only, the pin after the section
{
  const S = window.LexWriterSources, P = c => S.lawParts(c);
  assert.deepEqual(P('17-A M.R.S. § 201'), { cl: 'Me. Stat.', at: 'tit. 17-A, §', s: '201' });
  assert.deepEqual(P('18 Pa.C.S. § 6109'), { vol: '18', cl: 'Pa. Cons. Stat.', at: '§', s: '6109' });
  assert.deepEqual(P('720 ILCS 5/24-1'), { vol: '720', cl: 'Ill. Comp. Stat.', at: '', s: '5/24-1' });
  assert.deepEqual(P('Mass. Gen. Laws ch. 140, § 131'), { cl: 'Mass. Gen. Laws', at: 'ch. 140, §', s: '131' });
  assert.deepEqual(P('Md. Code Ann., Crim. Law § 4-203'), { cl: 'Md. Code Ann., Crim. Law', at: '§', s: '4-203' });
  assert.deepEqual(P('La. Civ. Code art. 2315'), { cl: 'La. Civ. Code', at: 'art.', s: '2315' });
  assert.deepEqual(P('Fed. R. Civ. P. 12'), { cl: 'Fed. R. Civ. P.', at: '', s: '12' });
  assert.deepEqual(P('N.Y. C.P.L.R. 3211'), { cl: 'N.Y. C.P.L.R.', at: '', s: '3211' });
  // a pin is filled in only where the path can be trusted
  const nb = (p, ...l) => [0, p, l.map(x => `<b class="usc-num">(${x})</b> `).join('') + 'words'];
  assert.deepEqual(S.surePaths([nb('a', 'a'), nb('a/1', '1'), nb('b', 'b'), nb('b/1', '1')]), [true, true, true, true]);
  assert.deepEqual(S.surePaths([nb('a', 'a'), nb('a/1', '1'), nb('a/1', '1'), nb('b/1', 'b', '1')]), [true, false, false, true]);
  assert.deepEqual(S.surePaths([nb('b', 'b'), [0, '', '(b–1) (1) “Crime” includes:'], nb('b/i', 'i'), nb('c', 'c')]), [true, true, false, true]);
  assert.deepEqual(S.surePaths([nb('1/a', '1a'), nb('1/a/2', '2'), nb('2', '2')]), [false, false, true]);
  const law = (id, c, o) => Object.assign({ k: 's', id }, P(c), o);
  const src2 = { a: law('me17a/201', '17-A M.R.S. § 201', { st: 'me', y: '2026' }), b: law('28a/Civil-12', 'Fed. R. Civ. P. 12', { rl: 1 }) };
  const items = [{ id: 1, fn: 1, s: 'a', pin: '(1)(A)', cap: true }, { id: 2, fn: 2, s: 'a', pin: '(2)', cap: true }, { id: 3, fn: 3, s: 'b', pin: '(b)(6)', sig: 'See', cap: true }, { id: 4, fn: 4, s: 'a', pin: '', cap: true }];
  const o = W.render(items, src2), say = i => W.text(o[i].runs);
  assert.equal(say(1), 'Me. Stat. tit. 17-A, § 201(1)(A) (2026)');
  assert.equal(say(2), 'Id. § 201(2)');
  assert.equal(say(3), 'See Fed. R. Civ. P. 12(b)(6)');
  assert.equal(say(4), 'Me. Stat. tit. 17-A, § 201');
  assert.ok(o[1].runs.find(r => r.sc && r.t === 'Me. Stat.'));
}
// a regulation's subsections come from the labels in its text; a label that could stand at two levels gives no pin
{
  const pins = ps => window.LexWriterSources.regPins(ps).map(p => p[1]);
  assert.deepEqual(window.LexWriterSources.regPins(['(a) Coverage. (1) The rules apply.', '(2) They cover:', '(i) States; and', '(ii) Tribes.', '(b) Scope of the program.']),
    [['The rules apply.', '(a)(1)'], ['They cover:', '(a)(2)'], ['States; and', '(a)(2)(i)'], ['Tribes.', '(a)(2)(ii)'], ['Scope of the program.', '(b)']]);
  assert.deepEqual(pins(['(g) One.', '(h) Two.', '(i) Three.', '(j) Four.']), [null, '(h)', '(i)', '(j)']);
  assert.deepEqual(pins('abcdefgh'.split('').map(c => `(${c}) x`).concat(['(1) y', '(i) could be (h)(1)(i) or (i)', '(j) z'])).slice(-3), ['(h)(1)', null, '(j)']);
  assert.deepEqual(pins(['(a) One.', '(b)-(c) [Reserved]', '(d) Four.', 'Closing words.']), ['(a)', null, '(d)', null]);
  assert.deepEqual(pins(['In this part:', 'Act means the Act.']), ['', '']);
}
console.log('article-writer: ok');
