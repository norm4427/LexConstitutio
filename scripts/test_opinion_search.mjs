// Offline regression tests against the production Search v2 module, with a tiny
// in-memory index in the format emitted by build_fulltext_index.py.
import assert from 'node:assert/strict';

const meta = { N: 3, levels: 31, k1: 1.2, block: 256, shards: 1, counts: { scotus: 2, circuit: 1 } };
const posting = [3, 'v:0/0,1/0,1/0'];
const body = (k, a, ...paragraphs) => ({ k, a, p: paragraphs.map(t => [t]), fn: [] });
const dissent = body('dissent', 'Justice O’Connor, with whom Justice Smith joins',
  'Freedom of speech is protected.', 'The press defends freedom of speech.');
dissent.fn = [['7', [['The freedom of'], ['speech'], ['Freedom of speech and the press.']]]];
globalThis.window = {
  LexCore: {
    async loadData(name) {
      if (name === 'optext-meta') return meta;
      if (name === 'scotus') return { cases: [{ id: 'test/a', dec: '1999-12-15' }, { id: 'test/b', y: 1999 }] };
      if (name === 'op-index') return {};
      if (name === 'votes') return { j: [['Justice Taylor']], c: { 'test/b': [1, 0, [[0, 1]], []] } };
      throw Error(name);
    },
    async loadScriptOnce() { throw Error('Test file unavailable'); }
  },
  LT_P: [{ freedom: posting, speech: posting, press: posting, liberty: posting }],
  LT_D: [[['A', 'Supreme Court · 1999', 0, 'test/a', 1],
    ['B', 'Supreme Court · 1999', 0, 'test/b', 0], ['C', 'Circuit · 2018-02-03', 1, 'ca1/2018/5', 0]]],
  OPINIONS: {
    'test/a': { ops: [body('majority', 'Justice Smith', 'Freedom and speech.', 'Speech about liberty.'), dissent] },
    'test/b': { ops: [body('majority', 'Justice Taylor', 'Freedom and speech. Speech!')] },
    'c/5': { ops: [body('majority', 'Judge Lee', '<i>Freedom of speech</i> in the press.')] }
  }
};
await import('../docs/app-search-text.js');
const X = window.LexText;
async function find(q, filters = {}, n = 10) {
  const { list } = await X.search(q, { filters });
  return X.snippets(list, q, { n, filters });
}
const supreme = { court: 'scotus' };
const authorFirst = await X.search('speech', { limit: 1, filters: { ...supreme, author: 'Taylor' } });
assert.equal(authorFirst.list[0].id, 'test/b');
assert.equal((await authorFirst.next())[0].id, 'test/a'); // missing votes are not a hard exclusion
const cases = await find('“freedom of speech”', supreme);
assert.equal(cases.length, 1);
assert.equal(cases[0].href, '#/case/test/a?tab=opinion&op=1&para=0');
assert.match(cases[0].snip, /<mark>Freedom of speech<\/mark>/);
assert.equal((await find('"freedom of speech"', { ...supreme, optype: 'majority' })).length, 0);
assert.equal((await find('"freedom of speech"', { ...supreme, author: 'Smith' })).length, 0);
assert.equal((await find('"freedom of speech"', { author: "O'Connor", optype: 'dissent' })).length, 1);
assert.equal((await find('freedom NEAR/1 speech')).length, 0);
assert.equal((await find('speech NEAR/2 freedom')).length, 3);
assert.equal((await find('speech NEAR/1 speech')).length, 1);
assert.equal((await find('"freedom of speech" NEAR/2 press', supreme))[0].href, '#/case/test/a?tab=opinion&op=1&para=1');
assert.equal((await find('"freedom of speech and the press"'))[0].href, '#/case/test/a?tab=opinion&op=1&fn=0&fp=2');
assert.equal((await find('"freedom of speech" "liberty"')).length, 0);
assert.equal((await find('freedom', { after: '1999-12-15', before: '1999-12-15' })).length, 1);
assert.equal((await find('freedom', { after: '1999', before: '1999' })).length, 2);
const circuit = await find('"freedom of speech"', { court: 'circuit', after: '2018', author: 'Lee' });
assert.equal(circuit[0].href, '#/circuit/ca1/2018/5?tab=opinion&para=0');
assert.match(circuit[0].snip, /&lt;i&gt;/);
await assert.rejects(find('speech NEAR/0 liberty'), /NEAR/);
await assert.rejects(find('speech NEAR/5'), /NEAR/);
await assert.rejects(find('"freedom'), /quotation/);
await assert.rejects(find('speech', { after: '2019-02-29' }), /YYYY/);
await assert.rejects(find('speech', { after: '2020', before: '2000' }), /start date/);
assert.equal((await find('speech', {}, 1)).length, 1); // no unchecked tail
const batch = await X.search('speech', { limit: 1 });
assert.equal(batch.more(), true);
assert.notEqual((await batch.next())[0].id, batch.list[0].id);
// Prefer stable, verified reader links, but preserve the paragraph for an ambiguous quote.
window.LC_OPINION = { verify: async () => ({ error: 'Ambiguous' }) };
assert.equal((await find('"freedom of speech"', supreme))[0].href, cases[0].href);
const stable = '#/case/test/a?tab=opinion&op=1&oid=abc&quote=Freedom+of+speech';
window.LC_OPINION.verify = async () => ({ href: stable });
assert.equal((await find('"freedom of speech"', supreme))[0].href, stable);
delete window.OPINIONS['test/a'];
const failed = await find('"freedom of speech"', supreme);
assert.equal(failed.failed, 1);
assert.equal(failed.length, 0);
console.log('Opinion search tests passed.');
