// Current state constitution provisions mapped to federal clauses (item 32).
// Run: node tests/state-federal-clauses.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const D = path.join(__dirname, '..', 'docs');
const load = (f, g) => { const w = {}; new Function('window', fs.readFileSync(path.join(D, f), 'utf8'))(w); return w[g]; };
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const window = { LexCore: { esc, fmt: String, fmtDate: d => d, loadData: () => Promise.reject(new Error('not in test')), hashFor: p => '#/' + p } };
new Function('window', 'location', 'document', fs.readFileSync(path.join(D, 'app-clause-hub.js'), 'utf8'))(window, { hash: '' }, {});
const SFC = load('data/state-federal-clauses.js', 'STATE_FED_CLAUSES');
const CX = load('data/clause-xwalk.js', 'CLAUSE_XWALK');
const expectedStates = ['il', 'ma', 'nh', 'vt', 'nj', 'va', 'ga', 'sc', 'de', 'al', 'ak', 'az', 'ar', 'ca', 'co', 'ct', 'fl', 'hi', 'id',
  'in', 'ia', 'ks', 'ky', 'la', 'me', 'md', 'mi', 'mn', 'ms',
  'mo', 'mt', 'ne', 'nv', 'nm', 'ny', 'nc', 'nd', 'oh', 'ok',
  'or', 'pa', 'ri', 'sd', 'tn', 'tx', 'ut', 'wa', 'wv', 'wi', 'wy'];
for (const st of expectedStates) {
  assert.ok(SFC.states[st], `${st.toUpperCase()} metadata present`);
  assert.ok(SFC.states[st].code === `${st}cons`, `${st.toUpperCase()} code matches`);
}
const seenByState = {};
for (const [slug, rows] of Object.entries(SFC.clauses)) {
  assert.ok(CX.c[slug], `Unknown federal slug: ${slug}`);
  for (const r of rows) {
    const [loc, t, n] = SFC.provisions[`${r.st}/${r.k}`];
    assert.ok(r.q && loc && t && (r.m === 'rule' || (r.m === 'checked' && n)));
    assert.ok(SFC.states[r.st], `Unknown state metadata for ${r.st}`);
    seenByState[r.st] = (seenByState[r.st] || 0) + 1;
  }
}
for (const st of expectedStates) {
  assert.ok(seenByState[st] >= 30, `Expected at least 30 mapped provisions for ${st.toUpperCase()}, got ${seenByState[st] || 0}`);
}
// A quotation must carry the words that make it a counterpart, not just the start of a long section
const MUST = { 'sixth-trial': /jury|peers|speedy,? (?:and )?public(?:,? and)?(?: impartial)? trial/i, counsel: /coun[sc]/i, confrontation: /face to face|confront/i, habeas: /habeas/i, takings: /property/i, 'contract-clause': /contract/i,
  'double-jeopardy': /jeopardy|twice put in|acquittal/i, 'self-incrimination': /against|incriminat/i, 'due-process-14': /laws? of the land|due process|due course of law/i, 'free-speech': /speech|speak|free communication of thoughts|freely communicating|communicate freely/i,
  'free-press': /press|publish|print/i, establishment: /relig[ie]o|sect|church|worship|ten commandments|creed/i, 'assembly-petition': /assembl|meet together|petition/i, 'third-amendment': /quarter/i, 'second-amendment': /arms|militia/i,
  pardon: /pardon|reprieve/i, appropriations: /appropriat|moneys|money/i, 'take-care': /faithful|enforcement of the laws/i, 'commander-in-chief': /commander|captain general/i, 'speech-debate': /speech|spoken|statement|words uttered/i,
  'impeachment-judgments': /remov(?:al|e)/i, 'article-v': /amend|convention/i, 'twenty-sixth-amendment': /18|eighteen/i, 'twenty-fourth-amendment': /tax/i };
for (const [slug, re] of Object.entries(MUST)) for (const r of SFC.clauses[slug]) assert.match(r.q, re, `${slug}: ${r.st} ${r.k} quotes the wrong words`);
const all = Object.values(SFC.clauses).flat();
for (const r of all) assert.doesNotMatch(r.q, /\[See |\[Annulled|HISTORY:|\(\d{4} \(\d+\)|Amended \d{4}|\[(?:Am|Ren|Add) |\[As amended by|\(Proposed by|\(Amended by|Referred to in Iowa Code|Paragraph \d+ amended by Amendment|Acts \d{4}, No\.|SECTION HISTORY:|CR \d{4},|Ratified on:|\(Adopted |\(As amended |\*So in original|Note: The amendments|Effective:\s|Article\s+[IVXLC]+,\s*Section\s+\d+\s*\||Amended by Laws|\[Created through|\[Constitution of 1859|History: Proposed|\[ AMENDMENT|\[\*See section|\[\d{4} J\.R\.|This section was amended by a resolution|Done in open convention/i, `${r.st} ${r.k}: editor's note inside the quotation`);
// No quotation ends inside a word or shows a note to the site's own editors
for (const r of all) assert.doesNotMatch(r.q, /[a-z]-$/, `${r.st} ${r.k} ends inside a word`);
for (const p of Object.values(SFC.provisions)) assert.doesNotMatch(p[2] || '', /reader copy/i);
assert.ok(all.some(r => r.st === 'nd' && r.k === 'I-6' && /^Neither slavery/.test(r.q)));
// Massachusetts: repealed or replaced words must not be shown as today's text
assert.ok(!all.some(r => r.st === 'ma' && ['P1-1', 'P1-3', 'P1-16'].includes(r.k)));
assert.ok(SFC.clauses.establishment.some(r => r.st === 'ma' && r.k === 'AM-103') && !SFC.clauses.establishment.some(r => r.st === 'ma' && r.k === 'AM-46'));
const html = window.LexClauseHub.statesTodayBody('second-amendment', SFC);
assert.match(html, /id="acs-states-today"/);
assert.match(html, /How the states word this/);
assert.match(html, /class="ach-st-pick"/);
assert.match(html, /<option value="wy">Wyoming<\/option>/);
assert.match(html, /Illinois · Art\. I, § 22/);
assert.match(html, /#\/code\/ilcons\/I-22/);
assert.match(html, /Subject only to the police power/);
assert.match(html, /Massachusetts · Pt\. 1, Art\. 17/);
assert.match(html, /New Hampshire · Pt\. I, Art\. 2-a/);
assert.match(html, /Vermont · Ch\. I, Art\. 16/);
assert.match(html, /Virginia · Art\. I, § 13/);
assert.match(html, /Georgia · Art\. I, § 1, ¶ 8/);
assert.match(html, /South Carolina · Art\. I, § 20/);
assert.match(html, /Delaware · Art\. I, § 20/);
assert.match(html, /Alabama · Art\. I, § 26/);
assert.match(html, /Alaska · Art\. I, § 19/);
assert.match(html, /Arizona · Art\. II, § 26/);
assert.match(html, /Arkansas · Art\. 2, § 5/);
assert.match(html, /Colorado · Art\. II, § 13/);
assert.match(html, /Connecticut · Art\. I, § 15/);
assert.match(html, /Florida · Art\. I, § 8/);
assert.match(html, /Hawaii · Art\. I, § 17/);
assert.match(html, /Idaho · Art\. I, § 11/);
assert.match(html, /Indiana · Art\. I, § 32/);
assert.match(html, /Iowa · Art\. I, § 1A/);
assert.match(html, /Kansas · Bill of Rts\. § 4/);
assert.match(html, /Kentucky · § 1/);
assert.match(html, /Louisiana · Art\. I, § 11/);
assert.match(html, /Maine · Art\. I, § 16/);
assert.match(html, /Maryland · Decl\. of Rts\. Art\. 28/);
assert.match(html, /Michigan · Art\. I, § 6/);
assert.match(html, /Mississippi · Art\. 3, § 12/);
assert.match(html, /Missouri · Art\. I, § 23/);
assert.match(html, /Montana · Art\. II, § 120/);
assert.match(html, /Nebraska · Art\. I, § 1/);
assert.match(html, /Nevada · Art\. I, § 11/);
assert.match(html, /New Mexico · Art\. II, § 6/);
assert.match(html, /North Carolina · Art\. I, § 30/);
assert.match(html, /North Dakota · Art\. I, § 1/);
assert.match(html, /Ohio · Art\. I, § 4/);
assert.match(html, /Oklahoma · Art\. II, § 26/);
assert.match(html, /Oregon · Art\. I, § 27/);
assert.match(html, /Pennsylvania · Art\. I, § 21/);
assert.match(html, /Rhode Island · Art\. I, § 22/);
assert.match(html, /South Dakota · Art\. VI, § 24/);
assert.match(html, /Tennessee · Art\. I, § 26/);
assert.match(html, /Texas · Art\. I, § 23/);
assert.match(html, /Utah · Art\. I, § 6/);
assert.match(html, /Washington · Art\. I, § 24/);
assert.match(html, /West Virginia · Art\. III, § 22/);
assert.match(html, /Wisconsin · Art\. I, § 25/);
assert.match(html, /Wyoming · Art\. 1, § 24/);
assert.match(window.LexClauseHub.statesTodayBody('religious-test', SFC), /New Jersey · Art\. I, ¶ 4/);
assert.match(window.LexClauseHub.statesTodayBody('religious-test', SFC), /Arkansas · Art\. 19, § 1/);
assert.match(window.LexClauseHub.statesTodayBody('religious-test', SFC), /Torcaso v\. Watkins/);
assert.match(window.LexClauseHub.statesTodayBody('religious-test', SFC), /Mississippi · Art\. 14, § 265/);
assert.match(window.LexClauseHub.statesTodayBody('religious-test', SFC), /Maryland · Decl\. of Rts\. Art\. 37/);
assert.match(window.LexClauseHub.statesTodayBody('religious-test', SFC), /Texas · Art\. I, § 4/);
assert.match(window.LexClauseHub.statesTodayBody('religious-test', SFC), /Pennsylvania · Art\. I, § 4/);
assert.match(window.LexClauseHub.statesTodayBody('thirteenth-amendment', SFC), /Vermont · Ch\. I, Art\. 1/);
assert.match(window.LexClauseHub.statesTodayBody('thirteenth-amendment', SFC), /#\/code\/nvcons\/I-17/);
assert.match(window.LexClauseHub.statesTodayBody('thirteenth-amendment', SFC), /#\/code\/necons\/I-2/);
assert.match(window.LexClauseHub.statesTodayBody('thirteenth-amendment', SFC), /#\/code\/ricons\/I-4/);
assert.match(window.LexClauseHub.statesTodayBody('pardon', SFC), /Georgia · Art\. IV, § 2, ¶ 2/);
assert.match(window.LexClauseHub.statesTodayBody('pardon', SFC), /#\/code\/mncons\/V-7/);
assert.match(window.LexClauseHub.statesTodayBody('pardon', SFC), /#\/code\/okcons\/VI-10/);
assert.match(window.LexClauseHub.statesTodayBody('free-speech', SFC), /#\/code\/macons\/AM-77/);
assert.match(window.LexClauseHub.statesTodayBody('fourth-amendment', SFC), /#\/code\/cacons\/I-1/);
assert.match(window.LexClauseHub.statesTodayBody('fourth-amendment', SFC), /#\/code\/flcons\/I-23/);
assert.match(window.LexClauseHub.statesTodayBody('fourth-amendment', SFC), /electronic data/);
assert.match(window.LexClauseHub.statesTodayBody('fourth-amendment', SFC), /electronic communications and data/);
assert.match(window.LexClauseHub.statesTodayBody('fourth-amendment', SFC), /telephone and telegraph/);
assert.match(window.LexClauseHub.statesTodayBody('fourth-amendment', SFC), /private affairs/);
assert.match(window.LexClauseHub.statesTodayBody('recess-appointments', SFC), /#\/code\/akcons\/III-27/);
assert.match(window.LexClauseHub.statesTodayBody('impeachment-trials', SFC), /#\/code\/mocons\/VII-2/);
assert.match(window.LexClauseHub.statesTodayBody('impeachment-trials', SFC), /#\/code\/nycons\/VI-24/);
assert.match(window.LexClauseHub.statesTodayBody('impeachment-trials', SFC), /#\/code\/necons\/III-17/);
assert.match(window.LexClauseHub.statesTodayBody('establishment', SFC), /#\/code\/cacons\/XVI-5/);
assert.match(window.LexClauseHub.statesTodayBody('establishment', SFC), /#\/code\/micons\/VIII-2/);
assert.match(window.LexClauseHub.statesTodayBody('presentment', SFC), /majority of all members elected/);
assert.match(window.LexClauseHub.statesTodayBody('presentment', SFC), /three-fifths of members elected/);
assert.ok(!all.some(r => r.st === 'co' && r.k === 'II-30b'));
assert.ok(!all.some(r => r.st === 'ca' && r.k === 'I-3' && r.q.includes('Section 7')));
assert.ok(!all.some(r => r.st === 'mi' && r.k === 'II-1'));
assert.ok(!all.some(r => r.st === 'pa' && r.k === 'VII-1'));
assert.ok(!all.some(r => r.st === 'wy' && r.k === 'VI-2'));
assert.equal(window.LexClauseHub.statesTodayBody('twentieth-effective', SFC), '');
console.log('state-federal-clauses ok:', Object.keys(SFC.clauses).length, 'federal clauses,', expectedStates.length, 'states');
