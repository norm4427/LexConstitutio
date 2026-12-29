// Acts of Congress (docs/app-acts.js): the file a law is in (same as scripts/build_acts.py), law ids from citations,
// name matching for the searches, an act page and a part page rendered into stand-in panes, the "Part of" panel on a
// Code section page, and Pub. L. links. Run: node tests/acts.cjs
const assert = require('node:assert/strict');
const els = {};
global.document = { getElementById: id => els[id] || (els[id] = { id, innerHTML: '', isConnected: true, hidden: true }), body: { appendChild() {} }, title: '' };
const app = { innerHTML: '', querySelector: () => ({ addEventListener() {} }) };
global.location = { hash: '', hostname: 'lexconstitutio.com', replace(h) { this.hash = h; } };
global.window = global;
window.LexCore = { app, fmtDate: d => d, codeTabs: () => '' };
global.fetch = () => Promise.resolve({ ok: true, json: () => Promise.resolve({ results: [
  { title: 'Final rule on sex discrimination', type: 'Rule', publication_date: '2024-04-29', html_url: 'https://www.federalregister.gov/d/2024-07915', agencies: [{ name: 'Education Department' }], effective_on: '2024-08-01' },
  { title: 'A proposal', type: 'Proposed Rule', publication_date: '2022-07-12', html_url: 'https://www.federalregister.gov/d/2022-13734', agencies: [] }] }) });
require('../docs/app-acts.js');
const A = window.LexActs;

// the same file numbers as build_acts.bucket (tests/test_acts.py)
assert.equal(A.bucketOf('pl-92-318'), 78);
assert.equal(A.bucketOf('rs'), 146);
assert.equal(A.bucketOf('1946-06-11-ch324'), 228);

// law ids from citations
assert.equal(A.lawIdOf('Pub. L. 92–318, title IX'), 'pl-92-318');
assert.equal(A.lawIdOf('June 11, 1946, ch. 324, § 10'), '1946-06-11-ch324');
assert.equal(A.lawIdOf('R.S. § 1979'), 'rs');
assert.deepEqual(A.creditLaws('(June 19, 1934, ch. 652, title II, § 230, as added Pub. L. 104–104, title V, § 509, Feb. 8, 1996, 110 Stat. 137; amended Pub. L. 105–277)'),
  { base: '1934-06-19-ch652', added: 'pl-104-104' });
assert.deepEqual(A.creditLaws('(R.S. § 1979; Pub. L. 96–170, § 1)'), { base: 'rs', added: null });
assert.equal(A._test.citeHref('Public Law 111-148'), '#/act/pl-111-148');
assert.equal(A._test.citeHref('P.L. 92–318'), '#/act/pl-92-318');
assert.equal(A._test.citeHref('92-318'), null);
assert.equal(A._test.partLabel('div-a/title-ix'), 'Division A, Title IX');

// names: exact names and hand-kept aliases first; the full name before its short form; a section number is not a year
const F = { v: '1', rp: '119-149', nb: 256, rows: [
  ['Civil Rights Act', 'pl-88-352', '', 'c', 70, '42/2000a', 56],
  ['Civil Rights Act of 1964', 'pl-88-352', '', 's', 66, '42/2000a', 56],
  ['Civil Rights Act of 1871', '1871-04-20-ch22', '', 'c', 60, '42/1983', 3],
  ['Title IX', 'pl-92-318', 'title-ix', 'c', 42, '20/1681', 8],
  ['Title IX of the Sarbanes-Oxley Act of 2002', 'pl-107-204', 'title-ix', 'p', 33, '18/1350', 2],
  ['Obamacare', 'pl-111-148', '', 'c', 63, '42/18001', 82],
  ['ACA', 'pl-100-233', '', 'a', 20, '12/2001', 10],
  ['ACA', 'pl-111-148', '', 'c', 63, '42/18001', 82],
  ['Section 1983', 'code:42/1983', '', 'x', 81, '42/1983', 1],
  ['Section 1988', 'code:42/1988', '', 'x', 70, '42/1988', 1]] };
const FX = A._test.prepFind(F);
// names from the hand-kept list join the mirror's, once each
{ const X = A._test.prepFind(F, [['FOIA', 'code:5/552', '', 'x', 75, '5/552', 1, ''], F.rows[0].slice()]); assert.equal(X.rows.length, F.rows.length + 1); assert(X.exact.has('foia')); }
// the Popular Name Tool's note in brackets is not part of the name
{ const X = A._test.prepFind({ rows: [['Dawes Act (Indians)', '1887-02-08-ch119', '', 'o', 5, '25/331', 8]] }); assert.equal(A.match(X, 'dawes act', 1)[0].how, 'exact'); }
// defined terms marked in a section's text: whole words, once each, singular or plural, a capitalised term only with its capital
{ const T = A._test.termSpans, t = 'An employer may not limit his employees, employee or State; the state of an employment agency’s non-employee rolls.';
  assert.deepEqual(T(t, [['employee', 0], ['employer', 1], ['State', 2], ['employment agency', 3], ['agency', 4]]).map(x => [t.slice(x[0], x[1]), x[2]]), [['employer', 1], ['employees', 0], ['State', 2], ['employment agency', 3]]); }
const names = (q, n) => A.match(FX, q, n || 3).map(h => `${h.row[0]}|${h.row[1]}`);
assert.deepEqual(names('title ix', 1), ['Title IX|pl-92-318']);
assert.equal(names('obamacare')[0], 'Obamacare|pl-111-148');
assert.equal(names('ACA')[0], 'ACA|pl-111-148');
assert.equal(names('civil rights act of 1964')[0], 'Civil Rights Act of 1964|pl-88-352');
assert.equal(names('Civil Rights Act')[0], 'Civil Rights Act|pl-88-352');
assert.deepEqual(names('Section 1983'), ['Section 1983|code:42/1983']);
assert.deepEqual(names('§ 1983'), ['Section 1983|code:42/1983']);
assert.deepEqual(names('first amendment'), []);

// Pub. L. links: plain text only, never inside an existing link
assert.equal(A.linkLaws('(Pub. L. 92–318, title IX; <a href="x">Pub. L. 93–568</a>)'),
  '(<a class="act-ref" href="#/act/pl-92-318">Pub. L. 92–318</a>, title IX; <a href="x">Pub. L. 93–568</a>)');

// pages, from data preloaded as the R2 files would set it
const REC = { id: 'pl-92-318', l: 'Pub. L. 92–318', d: '1972-06-23', c: 92, s: '86 Stat. 235', nm0: 'Education Amendments of 1972',
  nm: [['Education Amendments of 1972', '', 's', 'act', 'Short Title of 1972 Amendment', '20/1001'], ['Title IX', 'title-ix', 'c', 'part', 'Title IX of Pub. L. 92–318.', ''],
       ['Title IX of the Education Amendments of 1972', 'title-ix', 'p', 'part', '', ''], ['Patsy Takemoto Mink Equal Opportunity in Education Act', 'title-ix', 's', 'title', 'Short Title', '20/1681']],
  m: [['20/1681', 'title-ix', '901', ''], ['20/1682', 'title-ix', '902', ''], ['20/1001', 'title-i', '101', 'repealed']],
  a: [['7/326a', '1936-01-01-ch1', '', '5', 'title-viii', '806']], h: { '20/1681': 'Sex', '20/1682': 'Federal administrative enforcement' },
  rg: [['20', '1681', '1682', 2]], rga: [['7', '326a', '326a', 1]],
  p: { 'title-ix': { rg: [['20', '1681', '1682', 2]], n: 2, w: 900, cfr: [['34', '106', 2, 'Nondiscrimination on the Basis of Sex in Education Programs', 'Office for Civil Rights']], cfrN: 1,
    top: [['20/1681', 30, 323]], cc: [30, 323], tl: [['pl-100-259', '1988-03-22', 2]] } },
  tl: [['pl-100-259', '1988-03-22', 2]], ln: { 'pl-100-259': ['Civil Rights Restoration Act of 1987', 'Pub. L. 100–259', '1988-03-22'], '1936-01-01-ch1': ['', 'Act of Jan. 1, 1936, ch. 1', '1936-01-01'] },
  mjp: { 'title-ix': 'title9' }, dfN: 2, rfN: 1, rf: [['pl-88-352', 'title-vi', 2, '20/1681']], rbN: 1, rb: [['pl-100-259', 1, '20/1687']] };
window.USC_ACTS = { 78: { 'pl-92-318': REC } };
window.USC_ACT_TERMS = { 78: { 'pl-92-318': { df: [['program or activity', '20/1687', '', 'chapter', 'For the purposes of this chapter, the term “program or activity” …'],
  ['educational institution', '20/1681', 'c', 'chapter', '(c) “Educational institution” defined …']], du: { '20/1681': [0] } } } };
window.USC_C = { '20/1681': { rows: [['sc', '1992/90-918', '1992-02-26', 'Franklin v. Gwinnett County Public Schools', '503 U.S. 60', 9, [], 1, 0]] } };
const tick = () => new Promise(r => setTimeout(r, 0));
const show = async (route, q) => {
  Object.keys(els).forEach(k => delete els[k]);
  const params = new URLSearchParams(q || '');
  location.hash = '#/' + route + (q ? '?' + q : '');
  A.view(route.split('/'), params);
  for (let i = 0; i < 5; i++) await tick();
  return app.innerHTML + (els['act-pane'] || {}).innerHTML + ((els['act-fr'] || {}).innerHTML || '');
};
(async () => {
  let h = await show('act/pl-92-318');
  assert.match(h, /<h1>Education Amendments of 1972<\/h1>/);
  assert.match(h, /Pub\. L\. 92–318 · 86 Stat\. 235 · approved 1972-06-23 · 92nd Congress/);
  assert.match(h, /href="https:\/\/www\.govinfo\.gov\/link\/statute\/86\/235"/);
  assert.match(h, /href="#\/act\/pl-92-318\/title-ix">Title IX: Title IX of the Education Amendments of 1972/);
  assert.match(h, /Sections it added to other acts/);
  assert.doesNotMatch(h, /<li><b>Title IX of the Education Amendments of 1972/);   // a titled part is in the side panel, not "also known as"

  h = await show('act/pl-92-318/title-ix');
  assert.match(h, /<h1>Title IX of the Education Amendments of 1972<\/h1>/);
  assert.match(h, /Title IX of Pub\. L\. 92–318/);
  assert.match(h, /20 U\.S\.C\. §§ 1681–1682/);
  assert.match(h, /Major statutes page/);
  assert.match(h, /34 CFR Part 106: Nondiscrimination on the Basis of Sex/);
  assert.match(h, /Civil Rights Restoration Act of 1987/);

  h = await show('act/pl-92-318/title-ix', 'tab=sections');
  assert.match(h, /<td>§ 901<\/td><td><a href="#\/code\/20\/1681">20 U\.S\.C\. § 1681<\/a> Sex/);
  assert.doesNotMatch(h, /20 U\.S\.C\. § 1001/);   // title I is another part

  h = await show('act/pl-92-318/title-ix', 'tab=regs');
  assert.match(h, /Binding regulations now in force/);
  assert.match(h, /<span class="tag" title="binding once effective">Final rule<\/span>/);
  assert.match(h, /<span class="tag" title="not binding">Proposed rule<\/span>/);

  h = await show('act/pl-92-318/title-ix', 'tab=cases');
  assert.match(h, /Franklin v\. Gwinnett County Public Schools/);
  assert.match(h, /href="#\/case\/1992\/90-918"/);

  // an unknown part goes back to the act; an unknown law says so
  await show('act/pl-92-318/title-xx');
  assert.equal(location.hash, '#/act/pl-92-318');
  window.USC_ACTS[A.bucketOf('pl-99-999')] = window.USC_ACTS[A.bucketOf('pl-99-999')] || {};
  h = await show('act/pl-99-999');
  assert.match(h, /names no section as coming from this law/);

  // the "Part of" panel on 20 U.S.C. § 1681
  const el = { innerHTML: '', isConnected: true, hidden: true }, line = { innerHTML: '', hidden: true };
  A.mountSection(el, '20', '1681', { src: '(Pub. L. 92–318, title IX, § 901, June 23, 1972, 86 Stat. 373)' }, line);
  for (let i = 0; i < 4; i++) await tick();
  assert.equal(el.hidden, false);
  assert.equal(line.hidden, false);
  assert.match(line.innerHTML, /Part of <a href="#\/act\/pl-92-318\/title-ix">Title IX of the Education Amendments of 1972<\/a>, § 901/);
  assert.match(el.innerHTML, /href="#\/act\/pl-92-318">Education Amendments of 1972<\/a>/);
  assert.match(el.innerHTML, /§ 901, Title IX/);
  assert.match(el.innerHTML, /href="#\/act\/pl-92-318\/title-ix">Title IX of the Education Amendments of 1972/);
  // defined terms: the tab, and the terms a section uses on its page
  h = await show('act/pl-92-318', 'tab=terms');
  assert.match(h, /Defined terms <small>2<\/small>/);
  assert.match(h, /<dt>program or activity<\/dt><dd><a href="#\/code\/20\/1687">20 U\.S\.C\. § 1687<\/a>, for this chapter · used in 1 other section/);
  assert.match(h, /href="#\/code\/20\/1681\/c">20 U\.S\.C\. § 1681\(c\)<\/a>/);
  assert.match(el.innerHTML, /Defined terms used here.*program or activity/s);
  // related acts
  h = await show('act/pl-92-318', 'tab=related');
  assert.match(h, /Title VI of Civil Rights Restoration Act of 1987|Title VI of Pub\. L\. 88–352/);
  assert.match(h, /Laws that name this act <small>1<\/small>/);
  // state acts: a query that names a state looks in that state's own short titles
  assert.deepEqual(A.stateOf('Illinois Human Rights Act'), ['il', 'human rights act']);
  assert.deepEqual(A.stateOf('West Virginia Consumer Credit and Protection Act'), ['wv', 'consumer credit and protection act']);
  assert.equal(A.stateOf('Title IX'), null);
  window.USC_STATE_ACTS = { rows: [['Illinois Human Rights Act', 'il', 'il775', '5/1-101', 'act', '.0', '5/1-101', '5/10-104', 98, 's'],
    ['Penal Code', 'tx', 'txpe', '1.01', 'code', '*', '1.01', '71.05', 464, 's'], ['Human Rights Commission Act', 'ny', 'nyexc', '290', 'article', '.15', '290', '301', 12, 's']] };
  window.USC_STATES = { il: { short: 'ILCS', titles: [{ t: 'il775', num: '775', h: 'Human Rights' }] }, tx: { short: 'Texas', titles: [{ t: 'txpe', num: 'PE', h: 'Penal Code' }] } };
  let S = await A.lookupState('Illinois Human Rights Act', 3);
  assert.equal(S.length, 1);
  assert.equal(S[0].exact, true);
  assert.equal(S[0].href, '#/code/il775?open=.0');
  assert.match(S[0].meta, /^Illinois · ILCS 775: Human Rights · the act, 98 sections$/);
  S = await A.lookupState('Texas Penal Code', 3);
  assert.equal(S[0].href, '#/code/txpe');
  assert.match(S[0].meta, /the whole code, 464 sections/);
  console.log('acts: all checks passed');
})().catch(e => { console.error(e); process.exit(1); });
