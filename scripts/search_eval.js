#!/usr/bin/env node
/* Offline checks for the site search (docs/app-search.js) against the built index (docs/data/sx).

     node scripts/search_eval.js                 score the graded queries in scripts/search_eval_queries.json
     node scripts/search_eval.js -v              ... and print each query's top results
     node scripts/search_eval.js --subjects      the place of the leading case for queries that name a subject (-v lists them)
     node scripts/search_eval.js --old FILE      ... and score another version of app-search.js the same way
     node scripts/search_eval.js --tune          look for better ranking weights (coordinate ascent; prints, changes nothing)
     node scripts/search_eval.js --check         check that the page and the builder split text into the same words
     node scripts/search_eval.js -q "some query" print the results for one query
     node scripts/search_eval.js --recall [regex]  connector searches of opinion text against reading the opinions themselves:
                                                 none that matches may be missing (reads the published word index; needs the network)

   Metrics: MRR and success at 1 and 5 for the record each query means, nDCG at 10 with the other good answers, how
   often the best guess is that record, and how often a best guess is wrong. Runs in Node with no packages. */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm'), cp = require('child_process');
const ROOT = path.resolve(__dirname, '..'), DOCS = path.join(ROOT, 'docs');
const args = process.argv.slice(2), has = f => args.includes(f), val = f => { const i = args.indexOf(f); return i >= 0 ? args[i + 1] : null; };

/* ---- a small browser-like context that loads the site's scripts from docs/ */
function makeEnv(file) {
  const ctx = { console, Math, JSON, Map, Set, Promise, Date, RegExp, String, Number, Array, Object, Error, parseInt, parseFloat, isFinite,
    encodeURIComponent, decodeURIComponent, setTimeout, clearTimeout, TextEncoder, Uint8Array, Uint16Array, Int16Array, Uint32Array, Int32Array, Float32Array, Float64Array, URLSearchParams };
  ctx.window = ctx; ctx.self = ctx; ctx.location = { hash: '' };
  ctx.document = { readyState: 'complete', getElementById: () => null, addEventListener() {}, createElement: () => ({}) };
  ctx.addEventListener = () => {};
  vm.createContext(ctx);
  const run = f => vm.runInContext(fs.readFileSync(f, 'utf8'), ctx, { filename: f });
  const loadScriptOnce = src => {
    const f = path.join(DOCS, src.replace(/\?.*$/, ''));
    if (!fs.existsSync(f)) return Promise.reject(new Error('missing ' + f));
    run(f); return Promise.resolve();
  };
  const loadData = (name, g) => ctx[g] ? Promise.resolve(ctx[g]) : loadScriptOnce(`data/${name}.js`).then(() => ctx[g]);
  run(path.join(DOCS, '../site-data/articles/articles.js'));
  const articles = ctx.CL_DATA.articles, authorIndex = new Map();
  const nn = s => s.toLowerCase().replace(/[.,]/g, '').replace(/\s+/g, ' ').trim();
  for (const a of articles) for (const n of (a.a || [])) { const k = nn(n); if (!authorIndex.has(k)) authorIndex.set(k, { name: n, items: [] }); authorIndex.get(k).items.push(a); }
  ctx.LexCore = { app: {}, hashFor: (r, p) => '#/' + r + '?' + new URLSearchParams(p || {}), authorIndex, authorHref: n => '#/author/' + encodeURIComponent(n),
    articleHref: a => '#/article/' + a.id, articles, runSearch: () => ({ results: [] }), parseQuery: () => ({}), card: () => '', loadData, loadScriptOnce };
  // acts of Congress (app-acts.js) read their names from docs/data/usc/acts-find.js (scripts/build_acts.py); without the
  // file the act results are left out, as when the mirror cannot be reached
  const af = path.join(DOCS, 'data/usc/acts-find.js');
  if (fs.existsSync(af) && !has('--no-acts')) {
    ctx.LexCore.loadScriptOnce('app-acts.js'); run(af);
    for (const f of ['state-acts.js', 'states.js']) if (fs.existsSync(path.join(DOCS, 'data/usc', f))) run(path.join(DOCS, 'data/usc', f));
  }
  run(file);
  return ctx;
}

/* ---- the graded queries, resolved to links */
function allRecords(ctx) {
  const meta = ctx.SX_META, recs = [], types = Object.entries(meta.types);
  const typeAt = d => types.find(([, [a, b]]) => d >= a && d < b)[0];
  const HREF = { case: '#/case/', circuit: '#/circuit/', justice: '#/justice/', judge: '#/circuits/judge/', statute: '#/statutes/', clause: '#/corner/constitution?c=', guide: '#/guide/', corner: '#/corner/', book: '#/book/', work: '#/library/book/', doctrine: '#/doctrines/', issue: '#/issue/i', split: '#/split/' };
  for (let b = 0; b * meta.block < meta.N; b++) {
    vm.runInContext(fs.readFileSync(path.join(DOCS, 'data/sx/d-' + b + '.js'), 'utf8'), ctx);
    ctx.SX_D[b].forEach((r, i) => { const d = b * meta.block + i, t = typeAt(d); recs.push({ type: t, title: r[0], meta: r[1], href: r[2].charAt(0) === '#' ? r[2] : HREF[t] + r[2] }); });
  }
  for (const e of ctx.LexCore.authorIndex.values()) recs.push({ type: 'author', title: e.name, meta: '', href: ctx.LexCore.authorHref(e.name) });
  return recs;
}
function resolve(spec, recs, byType) {
  const [type, tre, mre] = spec, a = new RegExp(tre, 'i'), b = mre ? new RegExp(mre, 'i') : null;
  const r = (byType[type] || []).find(x => a.test(x.title) && (!b || b.test(x.meta)));
  return r ? r.href : null;
}

/* ---- metrics */
function ranked(R, includeArticles = false) {
  const all = [];
  for (const t in R.groups) if ((includeArticles || t !== 'article') && t !== 'mention') for (const c of R.groups[t]) all.push(c);
  all.sort((a, b) => b.score - a.score || (b.s || 0) - (a.s || 0));
  if (R.best) all.unshift(R.best);   // the page shows the best guess first
  const seen = new Set();
  return all.filter(c => !seen.has(c.href) && seen.add(c.href));
}
function judge(Q, list, best) {
  const grade = h => Q.wantH.includes(h) ? 3 : Q.okH.includes(h) ? 1 : 0;
  if (Q.nobest) return { nb: 1, bestWrong: best ? 1 : 0 };
  const first = list.findIndex(c => c.href === Q.wantH[0]);
  let dcg = 0;
  list.slice(0, 10).forEach((c, i) => { dcg += (Math.pow(2, grade(c.href)) - 1) / Math.log2(i + 2); });
  const ideal = [...Q.wantH.map(() => 3), ...Q.okH.map(() => 1)].slice(0, 10).reduce((s, g, i) => s + (Math.pow(2, g) - 1) / Math.log2(i + 2), 0);
  return { rr: first >= 0 ? 1 / (first + 1) : 0, s1: first === 0 ? 1 : 0, s5: first >= 0 && first < 5 ? 1 : 0, ndcg: ideal ? dcg / ideal : 0, rank: first,
    bestRight: best && best.href === Q.wantH[0] ? 1 : 0, bestWrong: best && !Q.wantH.includes(best.href) && !Q.okH.includes(best.href) ? 1 : 0 };
}
function summarize(rows0, queries0) {
  const all = rows0;
  const keep = rows0.map((r, i) => r.nb ? -1 : i).filter(i => i >= 0), rows = keep.map(i => rows0[i]), queries = keep.map(i => queries0[i]);
  const n = rows.length || 1, sum = k => rows.reduce((s, r) => s + r[k], 0);
  const wb = queries.map((q, i) => q.best ? rows[i] : null).filter(Boolean);
  return { n, MRR: sum('rr') / n, S1: sum('s1') / n, S5: sum('s5') / n, nDCG10: sum('ndcg') / n,
    bestHit: wb.length ? wb.reduce((s, r) => s + r.bestRight, 0) / wb.length : 0, bestWrong: all.reduce((s, r) => s + r.bestWrong, 0) / (all.length || 1) };
}
const fmtS = s => `MRR ${s.MRR.toFixed(3)}  S@1 ${s.S1.toFixed(3)}  S@5 ${s.S5.toFixed(3)}  nDCG@10 ${s.nDCG10.toFixed(3)}  best guess right ${s.bestHit.toFixed(3)}  wrong best ${s.bestWrong.toFixed(3)}`;
const objective = s => s.nDCG10 + 0.5 * s.S1 + 0.5 * s.bestHit - 1.5 * s.bestWrong;

async function runSet(ctx, queries, sync) {
  const L = ctx.LexSmart, rows = [], out = [];
  for (const Q of queries) {
    const R = sync ? L.analyze(Q.q, { noArticles: true }) : await L.search(Q.q, { noArticles: true });
    const list = ranked(R);
    rows.push(judge(Q, list, R.best)); out.push({ list, best: R.best });
  }
  return { rows, out };
}

/* ---- full text (app-search-text.js): --ft "query" prints the opinions that mention it, with snippets; --ftcheck compares
   the page's tokenizer with build_fulltext_index.py; --ftset FILE scores graded full-text queries */
async function fulltext() {
  const ctx = makeEnv(path.join(DOCS, 'app-search.js'));
  vm.runInContext(fs.readFileSync(path.join(DOCS, 'app-search-text.js'), 'utf8'), ctx, { filename: 'app-search-text.js' });
  const X = ctx.LexText;
  if (val('--ftT')) Object.assign(X._debug.T, JSON.parse(val('--ftT')));
  if (has('--ftcheck')) {
    const samples = ["Karoline Leavitt's press pool", 'José Álvarez-Machaín', 'Freedom of Speech, U.S. Const. amend. I', '42 U.S.C. § 1983', 'The Court’s holding in Roe', 'e.g., id. at 5; cf. ibid.', 'A 1 b 22 ccc'];
    const py = cp.execFileSync('python3', ['-c', `import sys, json, importlib.util
spec = importlib.util.spec_from_file_location('b', ${JSON.stringify(path.join(__dirname, 'build_fulltext_index.py'))}); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
print(json.dumps([b.words(s) for s in json.load(sys.stdin)]))`], { input: JSON.stringify(samples) }).toString();
    const P = JSON.parse(py);
    let bad = 0;
    samples.forEach((s, i) => { const j = X.tokenize(s); if (JSON.stringify(j) !== JSON.stringify(P[i])) { bad++; console.log('DIFFERENT:', s, '\n  page   ', j, '\n  builder', P[i]); } });
    console.log(bad ? `${bad} of ${samples.length} differ` : `all ${samples.length} samples split the same way`);
    if (bad) process.exit(1);
    return;
  }
  const show = async (q, k) => {
    await ctx.LexSmart.ensureIndex();
    const R0 = await ctx.LexSmart.search(q, { noArticles: true });
    const t0 = Date.now();
    const H = await X.search(q, { limit: k, alts: R0.ws });
    const t1 = Date.now();
    await X.snippets(H.list, q, { n: Math.min(k, 8), fixed: H.fixed });
    if (H.fixed) console.log('spelling:', JSON.stringify(H.fixed));
    console.log(`"${q}": ${H.total} opinions; ${t1 - t0} ms (+${Date.now() - t1} ms snippets)`);
    for (const c of H.list.slice(0, k)) console.log(' ', c.score.toFixed(1).padStart(5), c.title, '|', c.meta, c.all ? '' : '(some words)', c.exact ? '[as typed]' : '', '\n        ', c.href, '\n        ', (c.snip || '').replace(/<\/?mark>/g, '*').slice(0, 220));
    return H;
  };
  if (val('--ft')) return show(val('--ft'), +(val('-k') || 8));
  const spec = JSON.parse(fs.readFileSync(path.resolve(val('--ftset')), 'utf8')).queries;
  let rr = 0, s1 = 0, s5 = 0, n = 0;
  for (const Q of spec) {
    const H = await X.search(Q.q, { limit: 20 });
    await X.snippets(H.list, Q.q, { n: 8 });
    const want = Q.want.map(w => new RegExp(w, 'i'));
    const at = H.list.findIndex(c => want.some(w => w.test(c.title) || w.test(c.loc)));
    n++; if (at >= 0) { rr += 1 / (at + 1); if (at === 0) s1++; if (at < 5) s5++; }
    if (has('-v') || at !== 0) console.log(at === 0 ? 'ok  ' : at > 0 ? '~' + (at + 1) + '  ' : 'MISS', Q.q, '->', H.list.slice(0, 3).map(c => c.title).join(' | '));
  }
  console.log(`full text: ${n} queries  MRR ${(rr / n).toFixed(3)}  S@1 ${(s1 / n).toFixed(3)}  S@5 ${(s5 / n).toFixed(3)}`);
}

/* ---- recall of connector searches (LexText.bool): scripts/search_recall_queries.json, checked by reading every Supreme Court
   opinion here (docs/data/op, and every fifth of data/raw/op_cache when the build left it) with the page's own reader.
   A search the page calls exact may not miss an opinion; one whose list is exact may not hold a wrong one either. */
async function recall() {
  const cache = path.join(ROOT, 'data/raw/search_recall');
  fs.mkdirSync(cache, { recursive: true });
  const ctx = makeEnv(path.join(DOCS, 'app-search.js')), local = ctx.LexCore.loadScriptOnce;
  ctx.atob = atob;
  ctx.LexCore.loadScriptOnce = src => {
    if (!/^https:/.test(src)) return local(src);
    const f = path.join(cache, src.split('/').slice(-2).join('_').replace(/[^\w.-]/g, '_') + '-' + src.split('/').slice(-3)[0].slice(-13));
    if (!fs.existsSync(f)) try { cp.execFileSync('curl', ['-sSf', '--compressed', '--retry', '3', '-o', f, src]); } catch (e) { return Promise.reject(new Error('load ' + src)); }
    vm.runInContext(fs.readFileSync(f, 'utf8'), ctx); return Promise.resolve();
  };
  ctx.lcUrl = p => p;
  for (const f of ['app-boolean.js', 'app-search-text.js']) vm.runInContext(fs.readFileSync(path.join(DOCS, f), 'utf8'), ctx, { filename: f });
  const X = ctx.LexText, B = ctx.LexBool, dirs = [[path.join(DOCS, 'data/op'), 1], [path.join(ROOT, 'data/raw/op_cache'), 5]], texts = new Map(), heads = new Map();
  for (const [dir, step] of dirs) if (fs.existsSync(dir)) fs.readdirSync(dir).filter(f => f.endsWith('.js')).sort().forEach((f, i) => {
    if (i % step) return;
    const id = f.slice(0, -3).replace('_', '/');
    if (texts.has(id)) return;
    ctx.OPINIONS = {};
    vm.runInContext(fs.readFileSync(path.join(dir, f), 'utf8'), ctx);
    if (!ctx.OPINIONS[id]) return;
    texts.set(id, X._debug.units(ctx.OPINIONS[id], {}).map(u => u.t));
    heads.set(id, ctx.OPINIONS[id].ops.flatMap(o => [o.a || '', ...o.p.slice(0, 2).map(x => x[0])]));
  });
  await X.ensure();
  const built = new Set();   // the opinions the index holds: a newer file isn't a miss
  for (let b = 0; b * ctx.OPTEXT_META.block < ctx.OPTEXT_META.counts.scotus; b++) {
    await ctx.LexCore.loadScriptOnce(ctx.OPTEXT_META.base + 'd-' + b + '.js');
    for (const r of ctx.LT_D[b]) if (r && r[2] === 0) built.add(r[3]);
  }
  for (const id of [...texts.keys()]) if (!built.has(id)) texts.delete(id);
  console.log(`${texts.size} opinions read; index of ${ctx.OPTEXT_META.built}`);
  let bad = 0;
  for (const q of JSON.parse(fs.readFileSync(path.join(__dirname, 'search_recall_queries.json'), 'utf8')).queries) {
    const only = process.argv[process.argv.indexOf('--recall') + 1];
    if (only && !new RegExp(only, 'i').test(q)) continue;
    const ast = B.parse(q), want = [...texts].filter(([, us]) => B.locate(ast, us)).map(([id]) => id), t0 = Date.now();
    const H = await X.bool(ast, { limit: 500, filters: { court: 'scotus' } }), got = new Set((H.list || []).map(c => c.id));
    while (H.more && H.more()) for (const c of await H.next()) got.add(c.id);
    const missed = want.filter(id => !got.has(id)), extra = [];
    // the index also holds the words of an opinion's heading ("delivered the opinion of the Court"), which the reader leaves out
    if (H.exact) for (const id of got) if (texts.has(id) && !want.includes(id) && !B.locate(ast, heads.get(id).concat(texts.get(id)))) extra.push(id);
    const label = !H.list ? 'no list' : H.exact ? 'exact' : H.whole ? 'complete' : 'approximate', fail = extra.length || missed.length && H.whole;
    if (fail || !H.list) bad++;
    console.log(`${fail || !H.list ? 'FAIL' : 'ok  '} ${q.padEnd(44)} ${label.padEnd(11)} found ${want.length - missed.length} of ${want.length}${extra.length ? `, ${extra.length} that don't match` : ''}  ${Date.now() - t0} ms${fail ? '  ' + missed.concat(extra).slice(0, 4).join(' ') : ''}`);
  }
  if (bad) { console.log(`${bad} failed`); process.exit(1); }
}

(async () => {
  if (has('--recall')) return recall();
  if (has('--ft') || has('--ftcheck') || has('--ftset')) return fulltext();
  const file = val('--file') || path.join(DOCS, 'app-search.js');
  const ctx = makeEnv(file), L = ctx.LexSmart;
  await L.ensureIndex();
  if (has('--check')) return check(L);
  if (val('-q')) {
    const R = await L.search(val('-q'), {});
    console.log('best:', R.best ? R.best.title : '(none)');
    for (const c of ranked(R, true).slice(0, +(val('-k') || 15))) console.log(c.type.padEnd(8), c.score.toFixed(1).padStart(6), c.title, '|', c.meta, c.note ? '[' + c.note + ']' : '');
    return;
  }
  if (val('--selftest')) return selftest(ctx, +val('--selftest'));
  if (has('--subjects')) {   // the place of a leading case among the Supreme Court results, for queries that name a subject and no case
    const qs = JSON.parse(fs.readFileSync(path.join(__dirname, 'search_eval_subjects.json'), 'utf8')).queries;
    let rr = 0, s1 = 0, s5 = 0;
    for (const Q of qs) {
      const g = (await L.search(Q.q, {})).groups.case || [], at = g.findIndex(c => new RegExp(Q.want, 'i').test(c.title));
      if (at >= 0) { rr += 1 / (at + 1); s1 += at === 0; s5 += at < 5; }
      if (has('-v')) console.log(at < 0 ? 'MISS' : '#' + (at + 1) + '  ', Q.q, at === 0 ? '' : '-> ' + g.slice(0, 3).map(c => c.title.slice(0, 40)).join(' | '));
    }
    console.log(`subjects: ${qs.length} queries  MRR ${(rr / qs.length).toFixed(3)}  first ${(s1 / qs.length).toFixed(3)}  in the top five ${(s5 / qs.length).toFixed(3)}`);
    return;
  }
  const setFile = val('--set') || path.join(__dirname, 'search_eval_queries.json');
  const spec = JSON.parse(fs.readFileSync(path.resolve(setFile), 'utf8')).queries;
  const recs = allRecords(ctx), byType = {};
  for (const r of recs) (byType[r.type] || (byType[r.type] = [])).push(r);
  const queries = [];
  for (const Q of spec) {
    const wantH = (Q.want || []).map(s => resolve(s, recs, byType)), okH = (Q.ok || []).map(s => resolve(s, recs, byType)).filter(Boolean);
    if (Q.want.length && wantH.some(h => !h) || (!Q.want.length && !Q.nobest)) { console.log('(skipped: a wanted record is not in the index)', Q.q, JSON.stringify(Q.want)); continue; }
    queries.push(Object.assign({}, Q, { wantH, okH }));
  }
  const { rows, out } = await runSet(ctx, queries);
  const S = summarize(rows, queries);
  if (has('-v')) queries.forEach((Q, i) => {
    const r = rows[i], o = out[i];
    if (r.nb) { console.log(`${r.bestWrong ? 'WRONG BEST' : 'ok '} ${Q.q} (no single answer)${o.best ? ': best ' + o.best.title : ''}`); return; }
    console.log(`${r.s1 ? (Q.best && !r.bestRight ? "nobest" : "ok ") : r.s5 ? "~  " : "MISS"} ${Q.q}  (rank ${r.rank + 1}${o.best ? ', best: ' + o.best.title.slice(0, 50) : ''}${r.bestWrong ? ' WRONG BEST' : ''})`);
    if (!r.s1) for (const c of o.list.slice(0, 4)) console.log('       ', c.type.padEnd(8), c.score.toFixed(1).padStart(6), c.title.slice(0, 80), '|', (c.meta || '').slice(0, 40));
  });
  const tags = [...new Set(queries.map(q => q.tag))];
  console.log(`\nthis version (${queries.length} queries)\n  ${fmtS(S)}`);
  for (const t of tags) { const ix = queries.map((q, i) => q.tag === t ? i : -1).filter(i => i >= 0); console.log('   ', t.padEnd(8), fmtS(summarize(ix.map(i => rows[i]), ix.map(i => queries[i])))); }
  const old = val('--old');
  if (old) {
    const octx = makeEnv(old);
    await octx.LexSmart.ensureIndex(); if (octx.LexSmart.ensureCases) await octx.LexSmart.ensureCases();
    const sync = !(octx.LexSmart.search);
    const o = await runSet(octx, queries, sync);
    console.log(`\n${path.basename(old)}\n  ${fmtS(summarize(o.rows, queries))}`);
    for (const t of tags) { const ix = queries.map((q, i) => q.tag === t ? i : -1).filter(i => i >= 0); console.log('   ', t.padEnd(8), fmtS(summarize(ix.map(i => o.rows[i]), ix.map(i => queries[i])))); }
  }
  if (has('--tune')) await tune(ctx, queries, S);
})().catch(e => { console.error(e); process.exit(1); });

/* ---- coordinate ascent over the ranking weights (Metzler & Croft 2007): one weight at a time, keep a change only if
   the objective improves on every fold's held-out half as well as overall, so the set is not simply memorised */
async function tune(ctx, queries, S0) {
  const T = ctx.LexSmart._debug.T, keys = Object.keys(T), score = async qs => { const { rows } = await runSet(ctx, qs); return objective(summarize(rows, qs)); };
  const halves = [queries.filter((q, i) => i % 2 === 0), queries.filter((q, i) => i % 2 === 1)];
  let best = await score(queries);
  console.log('\ntuning from objective', best.toFixed(4));
  for (let round = 0; round < 3; round++) {
    let moved = false;
    for (const k of keys) {
      const v0 = T[k];
      for (const f of [0.5, 0.75, 0.9, 1.1, 1.3, 1.6, 2]) {
        T[k] = v0 * f;
        const s = await score(queries);
        if (s > best + 1e-4) {
          const h = await Promise.all(halves.map(score)); T[k] = v0; const h0 = await Promise.all(halves.map(score)); T[k] = v0 * f;
          if (h[0] >= h0[0] - 1e-9 && h[1] >= h0[1] - 1e-9) { best = s; console.log(`  ${k}: ${v0.toFixed(3)} -> ${T[k].toFixed(3)}  objective ${s.toFixed(4)}`); moved = true; break; }
        }
        T[k] = v0;
      }
    }
    if (!moved) break;
  }
  const { rows } = await runSet(ctx, queries);
  console.log('tuned:', JSON.stringify(Object.fromEntries(keys.map(k => [k, +T[k].toFixed(3)]))));
  console.log('  ' + fmtS(summarize(rows, queries)));
}

/* ---- the page and the builder must split text the same way, or words will not be found */
async function check(L) {
  const assert = require('node:assert/strict');
  for (const q of ['AR-15', 'AR15', 'AR 15', 'AR‑15s', 'AR–15']) {
    const results = await L.search(q, {});
    assert.ok(results.groups.article?.some(a => /Short-Barrel Firearms/.test(a.title)), q);
    assert.equal(results.parsed.ws.join(','), 'ar15', q);
    assert.ok(!results.groups.circuit?.some(c => /AR State Conference/.test(c.title)), q);
  }
  const samples = ['AR-15', 'AR 15', 'AR‑15s', 'K–12', 'AK-47', 'M-16', 'B-52', '15 U.S.C.', 'Simon Ateba v. Karoline Leavitt', 'Chevron U. S. A. Inc. v. Natural Resources Defense Council, Inc.', 'U.S. v. Smith', 'United States ex rel. O’Brien',
    'Brown v. Bd. of Educ. of Topeka', 'José Álvarez-Machaín', 'N.L.R.B. v. Jones & Laughlin Steel Corp.', 'Fed. Appx. 123', '42 U.S.C. § 1983', 'In re Gault', "Humphrey's Executor v. U. S."];
  const py = cp.execFileSync('python3', ['-c', `import sys, json, importlib.util
spec = importlib.util.spec_from_file_location('b', ${JSON.stringify(path.join(__dirname, 'build_search_v2.py'))}); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
print(json.dumps([b.toks(s) for s in json.load(sys.stdin)]))`], { input: JSON.stringify(samples) }).toString();
  const P = JSON.parse(py);
  let bad = 0;
  samples.forEach((s, i) => { const j = L._toks(s); if (JSON.stringify(j) !== JSON.stringify(P[i])) { bad++; console.log('DIFFERENT:', s, '\n  page   ', j, '\n  builder', P[i]); } });
  console.log(bad ? `${bad} of ${samples.length} differ` : `all ${samples.length} samples split the same way`);
  if (bad) process.exit(1);
}

/* ---- every record should be found by its own title: N records of each kind at random (a fixed seed), searched by
   title; counts how often that record, or one of the same name, comes first and in the top 5, and the slowest query */
async function selftest(ctx, n) {
  const L = ctx.LexSmart, recs = allRecords(ctx), byType = {};
  for (const r of recs) (byType[r.type] || (byType[r.type] = [])).push(r);
  let seed = 7; const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
  const key = t => L._toks(t).join(' ');
  for (const [type, list] of Object.entries(byType)) {
    let s1 = 0, s5 = 0, done = 0, slow = 0, slowQ = '';
    const misses = [];
    for (let k = 0; k < Math.min(n, list.length); k++) {
      const r = list[Math.floor(rnd() * list.length)], t0 = Date.now();
      const R = await L.search(r.title, { noArticles: true });
      const ms = Date.now() - t0; if (ms > slow) { slow = ms; slowQ = r.title; }
      const top = ranked(R).slice(0, 5), hit = top.findIndex(c => c.href === r.href || (c.type === r.type && key(c.title) === key(r.title)));
      done++; if (hit === 0) s1++; if (hit >= 0) s5++; else if (misses.length < 3) misses.push(r.title + ' -> ' + (top[0] ? top[0].title : '(nothing)'));
    }
    console.log(type.padEnd(8), `first ${(s1 / done).toFixed(3)}  top 5 ${(s5 / done).toFixed(3)}  of ${done}; slowest ${slow} ms (${slowQ.slice(0, 50)})`);
    for (const m of misses) console.log('         miss:', m.slice(0, 140));
  }
  // odd input must not throw
  for (const q of ['', ' ', '"', '""', 'v.', 'v', '§', '§§', '((', '\\', 'a', '1', '0', '-', '--', 'No.', 'U.S.', '410 U.S.', 'F.4th', '"roe', 'roe"', 'x'.repeat(300), 'ö', '中文', '🙂', 'the of and', '2025', 'circuit', 'ninth circuit', 'supreme court', 'justice', 'judge'])
    await L.search(q, { noArticles: true }).catch(e => { console.log('THREW on', JSON.stringify(q), e.message); process.exitCode = 1; });
  console.log('odd input: done');
}
