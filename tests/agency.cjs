// Agency decisions (docs/app-agency.js): a GAO decision row (outcome chip, digest, links to cited decisions, FAR sections
// and printed volumes, redacted and PDF-only copies) and the agency directory. Run: node tests/agency.cjs
const assert = require('node:assert/strict');
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
global.window = { LexCore: { app: {}, esc, fmt: n => String(n), fmtDate: d => d } };
global.location = { hash: '' };
require('../docs/app-agency.js');
const { row, dirRow, href, farHref, textLink, cgLink } = window.LexAgency._test;

const I = { gao: {
  types: { protest: ['Bid protest', 3], approp: ['Appropriations law', 1] },
  outcomes: { sustained: ['Sustained', 1], denied: ['Denied', 2], mixed: ['Mixed result', 0] },
  agencies: [['army', 'Department of the Army', 2], ['gsa', 'General Services Administration', 1]],
  volumes: [[16, 'July 1, 1936 to June 30, 1937', 'https://www.govinfo.gov/content/pkg/GOVPUB-GA1-x/pdf/GOVPUB-GA1-x.pdf', 'd']]
} };

// a sustained protest with a cited decision, a FAR section, a Comp. Gen. citation with and without a scanned volume
let h = row(['GAOREPORTS-B-297215', ['B-297215', 'B-297215.2'], 'Systems Plus, Inc.', '2005-12-16', 'protest', 'sustained', ['army'],
  'Protest of agency\'s evaluation is sustained.', ['B-290599'], ['15.404-1'], 1, ['16 Comp. Gen. 5', '74 Comp. Gen. 12'], 1], I);
assert.match(h, /id="b-B-297215"/);
assert.match(h, /<b class="fr-num">B-297215; B-297215\.2<\/b>/);
assert.match(h, /href="https:\/\/www\.govinfo\.gov\/content\/pkg\/GAOREPORTS-B-297215\/html\/GAOREPORTS-B-297215\.htm"/);
assert.match(h, /ag-out win">Sustained</);
assert.match(h, /Redacted version/);
assert.match(h, /2005-12-16 · Bid protest · Department of the Army/);
assert.match(h, /href="#\/code\/agency\?b=B-290599">B-290599</);
assert.match(h, /href="#\/code\/cfr\/48\/15\?s=15\.404-1"/);
assert.match(h, /GOVPUB-GA1-x\.pdf"[^>]*>16 Comp\. Gen\. 5</);
assert.match(h, /<span class="tag">74 Comp\. Gen\. 12<\/span>/);
assert.match(h, /agency&#39;s evaluation/);

// PDF only, no outcome (appropriations opinion), long digest shortened with a button, escaping
const long = 'The agency may use its appropriation for the dinner. '.repeat(12) + '<script>';
h = row(['GAOREPORTS-B-227683', ['B-227683'], '<b>GAO Report</b>', '1996-01-02', 'approp', '', [], long, [], [], 0, [], 0], I);
assert.match(h, /GAOREPORTS-B-227683\/pdf\/GAOREPORTS-B-227683\.pdf"/);
assert.match(h, /PDF only/);
assert.doesNotMatch(h, /ag-out/);
assert.doesNotMatch(h, /Redacted/);
assert.match(h, /data-full=/);
assert.doesNotMatch(h, /<script>|<b>GAO/);
assert.doesNotMatch(h, /ag-links/);

assert.equal(href({ y: 2005, t: '', b: 'B-1' }), '#/code/agency?y=2005&b=B-1');
assert.equal(href({}), '#/code/agency');
assert.equal(farHref('52.212-2'), '#/code/cfr/48/52?s=52.212-2');
assert.equal(textLink('P', 1), 'https://www.govinfo.gov/content/pkg/P/html/P.htm');
assert.match(cgLink('16 Comp. Gen. 5', I.gao.volumes), /target="_blank"/);

// directory: link-only agencies vs the GAO collection
assert.match(dirRow(['ftc', 'Federal Trade Commission', 'Adjudicative opinions', 'https://www.ftc.gov/x', 'www.ftc.gov', 'link']), /Link only/);
// agencies with a reader of their own lead to it
for (const [id, at] of [['eoir', 'bia'], ['nlrb', 'nlrb'], ['mspb', 'mspb'], ['ptab', 'ptab'], ['oshrc', 'oshrc'], ['eab', 'eab']]) assert.match(dirRow([id, 'Name', 'Cases', 'https://www.example.gov/x', 'www.example.gov', 'link']), new RegExp(`href="#/code/agency/${at}"`));
assert.match(dirRow(['gao', 'GAO', 'protests', 'https://www.gao.gov/legal', '', 'partial']), /href="#\/code\/agency">Decisions 1995 to 2008 here/);
console.log('agency: all checks passed');
