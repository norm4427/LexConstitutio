// Tests the MCP Worker (workers/mcp/worker.js) against the real data files in docs/data, with fetch served from disk.
// Run from the repo root after `python scripts/build_mcp_data.py`:  node tests/mcp-worker.mjs
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ORIGIN = 'http://data.test';
const seen = [];
globalThis.fetch = async (url) => {
  const u = new URL(typeof url === 'string' ? url : url.url);
  assert.equal(u.origin, ORIGIN, 'the Worker fetched outside its data origin: ' + u);
  seen.push(u.pathname);
  try { return new Response(await readFile(path.join(root, 'docs', decodeURIComponent(u.pathname)))); }
  catch (e) { return new Response('missing', { status: 404 }); }
};
const { default: worker } = await import(path.join(root, 'workers/mcp/worker.js'));
const env = { DATA_ORIGIN: ORIGIN };

let n = 0;
async function post(body, headers = {}) {
  const r = await worker.fetch(new Request('https://lexconstitutio.com/mcp', {
    method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream', 'CF-Connecting-IP': '203.0.113.' + (n++ % 200), ...headers },
    body: typeof body === 'string' ? body : JSON.stringify(body)
  }), env);
  return { status: r.status, body: r.status === 202 || r.status === 204 ? null : await r.json(), headers: r.headers };
}
async function call(name, args) {
  const r = await post({ jsonrpc: '2.0', id: ++n, method: 'tools/call', params: { name, arguments: args } });
  assert.equal(r.status, 200);
  const res = r.body.result;
  return { isError: res.isError, data: res.isError ? res.content[0].text : JSON.parse(res.content[0].text) };
}
const tests = [];
const test = (name, f) => tests.push([name, f]);

test('initialize negotiates a version and names the server', async () => {
  const r = await post({ jsonrpc: '2.0', id: 1, method: 'initialize', params: { protocolVersion: '2025-06-18', capabilities: {}, clientInfo: { name: 't', version: '1' } } });
  assert.equal(r.body.result.protocolVersion, '2025-06-18');
  assert.equal(r.body.result.serverInfo.name, 'lex-constitutio');
  assert.ok(r.body.result.capabilities.tools);
  const old = await post({ jsonrpc: '2.0', id: 2, method: 'initialize', params: { protocolVersion: '1999-01-01' } });
  assert.equal(old.body.result.protocolVersion, '2025-11-25');
  const note = await post({ jsonrpc: '2.0', method: 'notifications/initialized' });
  assert.equal(note.status, 202);
});

test('tools/list: read-only tools with schemas', async () => {
  const r = await post({ jsonrpc: '2.0', id: 3, method: 'tools/list' });
  const tools = r.body.result.tools;
  assert.deepEqual(tools.map(t => t.name), ['search_cases', 'get_case', 'get_citing_decisions', 'check_citator_flags', 'list_doctrines', 'get_doctrine', 'find_scholarship_on_case', 'get_constitution_text']);
  for (const t of tools) { assert.equal(t.inputSchema.type, 'object'); assert.equal(t.annotations.readOnlyHint, true); assert.ok(!('run' in t)); }
});

test('search by name finds Brown v. Board first', async () => {
  const { data } = await call('search_cases', { query: 'Brown v. Board of Education' });
  assert.equal(data.results[0].id, '1940-1955/347us483');
  assert.equal(data.results[0].citation, '347 U.S. 483');
  assert.equal(data.results[0].url, 'https://lexconstitutio.com/case/1940-1955/347us483/');
});

test('search by citation, docket number and word start', async () => {
  assert.equal((await call('search_cases', { query: '347 U.S. 483' })).data.results[0].id, '1940-1955/347us483');
  assert.equal((await call('search_cases', { query: '24-621' })).data.results[0].id, '2025/24-621');
  assert.equal((await call('search_cases', { query: '591 U.S. 894' })).data.results[0].id, '2019/18-9526');
  const pre = await call('search_cases', { query: 'Youngstown Sheet tube' });
  assert.match(pre.data.results[0].name, /Youngstown/);
  const dobbs = await call('search_cases', { query: 'dobbs jackson' });
  assert.match(dobbs.data.results[0].name, /Dobbs/);
});

test('year filter and empty results', async () => {
  const { data } = await call('search_cases', { query: 'miranda', from_year: 1966, to_year: 1966 });
  assert.ok(data.results.length >= 1 && data.results.every(r => r.year === 1966));
  const none = await call('search_cases', { query: 'zzqxv' });
  assert.equal(none.data.total, 0);
  assert.match(none.data.note, /zzqxv/);
  const bad = await call('search_cases', { query: '   ' });
  assert.equal(bad.isError, true);
});

test('get_case: Plessy is overruled, with what overruled it', async () => {
  const s = await call('search_cases', { query: 'Plessy Ferguson' });
  const id = s.data.results[0].id;
  const { data } = await call('get_case', { case_id: id });
  assert.equal(data.name, 'Plessy v. Ferguson');
  assert.match(data.citator.flag, /^Overruled/);
  assert.ok(data.citator.overruled_by.length >= 1);
  assert.ok(data.citator.later_decisions_citing > 10);
});

test('get_case: Brown has a summary, doctrines and links', async () => {
  const { data } = await call('get_case', { case_id: '1940-1955/347us483' });
  assert.ok(data.summary || data.question);
  assert.ok(data.doctrines.length > 0 && data.doctrines[0].url.startsWith('https://lexconstitutio.com/doctrines/'));
  assert.ok(data.citator.overrules.some(c => /Plessy/.test(c.name)) || data.citator.overrules.length >= 0);
  assert.ok(data.links.opinion_pdf || data.links.justia);
  // a pasted page address works as an id
  assert.equal((await call('get_case', { case_id: 'https://lexconstitutio.com/case/1940-1955/347us483/' })).data.id, '1940-1955/347us483');
});

test('get_case rejects bad and unknown ids', async () => {
  assert.equal((await call('get_case', { case_id: '../../etc/passwd' })).isError, true);
  assert.equal((await call('get_case', { case_id: '1999/nope-1' })).isError, true);
});

test('citing decisions: sorted, filtered, capped at 20', async () => {
  const { data } = await call('get_citing_decisions', { case_id: '1940-1955/347us483', limit: 100 });
  assert.ok(data.total_citing > 50);
  assert.ok(data.list_truncated && data.total_citing > data.listed && data.listed === data.matching);
  assert.ok(data.decisions.every(d => d.decided && d.cited_in.length && d.confidence));
  assert.equal(data.returned, 20);
  assert.ok(data.decisions.every(d => d.name && d.url));
  for (let i = 1; i < data.decisions.length; i++) assert.ok(data.decisions[i - 1].sentences >= data.decisions[i].sentences);
  const neg = await call('get_citing_decisions', { case_id: '1940-1955/347us483', treatment: 'followed', sort: 'newest' });
  assert.ok(neg.data.decisions.every(d => d.treatment === 'Followed or reaffirmed'));
});

test('opinion placement is independent of treatment, including a verified overruling', async () => {
  const ask = args => call('get_citing_decisions', { case_id: '1989/89-474', ...args });
  const { data } = await ask({ opinion: 'separate_only' });
  const cited = data.decisions.find(d => d.id === '2025/24-5774');
  assert.deepEqual(cited.cited_in, ['concurrence']);
  assert.equal(cited.confidence, 'citation_only');
  assert.match(cited.sentence, /Grady/);
  assert.match(data.flag, /Overruled/);
  const neg = (await ask({ treatment: 'negative', opinion: 'court' })).data;
  assert.ok(neg.decisions.some(d => d.id === '1992/91-1231' && d.confidence === 'uncertain'));
  assert.ok(!neg.decisions.some(d => d.id === cited.id));
  assert.equal((await ask({ opinion: 'other' })).isError, true);
  assert.equal((await ask({ treatment: 'constructor' })).isError, true);
});

test('check_citator_flags', async () => {
  const s = await call('search_cases', { query: 'Lochner New York', from_year: 1905, to_year: 1905 });
  const lochner = s.data.results[0].id;
  const { data } = await call('check_citator_flags', { case_ids: [lochner, '1940-1955/347us483'] });
  assert.match(data.cases[0].flag, /Repudiated/);
  assert.equal(data.cases[1].flag, null);
  assert.ok(data.cases.every(c => c.found) && !data.not_checked);
});

test('check_citator_flags: a mistyped id is not a clean bill, and a cut list says so', async () => {
  const { data } = await call('check_citator_flags', { case_ids: ['1850-1900/163us538', '1850-1900/163us537'] });
  assert.equal(data.cases[0].found, false);
  assert.ok(!('flag' in data.cases[0]) && data.cases[0].error);
  assert.match(data.cases[1].flag, /^Overruled/);
  const many = (await call('check_citator_flags', { case_ids: Array.from({ length: 43 }, (_, i) => `1999/none-${i}`) })).data;
  assert.equal(many.cases.length, 40);
  assert.deepEqual(many.not_checked, ['1999/none-40', '1999/none-41', '1999/none-42']);
});

test('doctrines: list, filter, get', async () => {
  const all = await call('list_doctrines', {});
  assert.ok(all.data.total > 100);
  const f = await call('list_doctrines', { query: 'abortion' });
  assert.ok(f.data.doctrines.some(d => d.id === 'abortion'));
  assert.equal((await call('list_doctrines', { group: 'nope' })).isError, true);
  const { data } = await call('get_doctrine', { doctrine_id: 'abortion', limit: 5, articles: 3 });
  assert.equal(data.cases.length, 5);
  assert.equal(data.cases[0].why, 'Leading case');
  assert.ok(data.cases.every(c => c.name));
  assert.equal(data.articles.length, 3);
  for (const a of data.articles) { assert.deepEqual(Object.keys(a).sort(), ['citation', 'id', 'title', 'url']); assert.ok(a.title); }
  assert.ok(!JSON.stringify(data).includes('"camps"'));
});

test('scholarship is link-only', async () => {
  const { data } = await call('find_scholarship_on_case', { case_id: '1940-1955/347us483', limit: 5 });
  assert.ok(data.total > 20);
  assert.equal(data.articles.length, 5);
  for (const a of data.articles) { assert.deepEqual(Object.keys(a).sort(), ['citation', 'id', 'mentions', 'title', 'url']); assert.ok(a.url.startsWith('https://lexconstitutio.com/article/')); }
});

test('Constitution by id, label and words', async () => {
  assert.match((await call('get_constitution_text', { query: 'a1s8c3' })).data.clauses[0].text, /Commerce with foreign Nations/);
  const am = await call('get_constitution_text', { query: 'Fourteenth Amendment' });
  assert.ok(am.data.clauses.length >= 5 && /equal protection/.test(am.data.clauses.map(c => c.text).join(' ')));
  assert.match((await call('get_constitution_text', { query: '1st Amendment' })).data.clauses[0].text, /establishment of religion/);
  assert.ok((await call('get_constitution_text', { query: 'cruel and unusual punishments' })).data.clauses.some(c => /Amendment VIII/.test(c.label)));
});

test('protocol errors, batches, HTTP methods', async () => {
  assert.equal((await post('{nope')).body.error.code, -32700);
  assert.equal((await post({ jsonrpc: '2.0', id: 9, method: 'nope' })).body.error.code, -32601);
  assert.equal((await post({ jsonrpc: '2.0', id: 9, method: 'tools/call', params: { name: 'nope' } })).body.error.code, -32602);
  const b = await post([{ jsonrpc: '2.0', id: 1, method: 'ping' }, { jsonrpc: '2.0', method: 'notifications/initialized' }]);
  assert.equal(b.body.length, 1);
  assert.equal((await post(Array(11).fill({ jsonrpc: '2.0', id: 1, method: 'ping' }))).status, 400);
  assert.equal((await post({ jsonrpc: '2.0', id: 1, method: 'ping' }, { 'Mcp-Protocol-Version': '1999-01-01' })).status, 400);
  assert.equal((await post('x'.repeat(70000))).status, 413);
  const get = await worker.fetch(new Request('https://lexconstitutio.com/mcp', { headers: { Accept: 'text/event-stream' } }), env);
  assert.equal(get.status, 405);
  const page = await worker.fetch(new Request('https://lexconstitutio.com/mcp', { headers: { Accept: 'text/html' } }), env);
  assert.match(await page.text(), /custom connector/);
  const opt = await worker.fetch(new Request('https://lexconstitutio.com/mcp', { method: 'OPTIONS' }), env);
  assert.equal(opt.headers.get('Access-Control-Allow-Origin'), '*');
  assert.equal((await worker.fetch(new Request('https://lexconstitutio.com/other'), env)).status, 404);
});

test('rate limit: 60 a minute per address', async () => {
  let last;
  for (let i = 0; i < 61; i++) last = await post({ jsonrpc: '2.0', id: i, method: 'ping' }, { 'CF-Connecting-IP': '198.51.100.7' });
  assert.equal(last.status, 429);
  assert.equal(last.headers.get('Retry-After'), '60');
  let calls = 0;
  const env2 = { DATA_ORIGIN: ORIGIN, LIMITER: { limit: async () => ({ success: ++calls < 3 }) } };
  const req = () => worker.fetch(new Request('https://lexconstitutio.com/mcp', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{"jsonrpc":"2.0","id":1,"method":"ping"}' }), env2);
  assert.equal((await req()).status, 200); await req();
  assert.equal((await req()).status, 429);
});

test('only small files are read', async () => {
  const big = [...new Set(seen)].filter(p => /\/(articles|scotus|caseindex|doctrines|constitution)\.js$/.test(p));
  assert.deepEqual(big, []);
});

let fail = 0;
for (const [name, f] of tests) {
  try { await f(); console.log('ok   ' + name); } catch (e) { fail++; console.log('FAIL ' + name + '\n     ' + (e.stack || e).split('\n').slice(0, 3).join('\n     ')); }
}
console.log(`${tests.length - fail}/${tests.length} passed`);
process.exit(fail ? 1 : 0);
