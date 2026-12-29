/* Agency guidance and the courts (docs/app-guidance.js): the page of rulings, the mark on a document's row, and the box on Code
   sections and CFR parts. Run: node tests/guidance-court.cjs */
const assert = require('assert'), fs = require('fs'), path = require('path'), vm = require('vm');
const DOCS = path.join(__dirname, '..', 'docs');
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const loaded = [], win = { lcUrl: x => x };
const el = () => ({ hidden: true, isConnected: true, html: '', insertAdjacentHTML(at, h) { this.html = at === 'afterbegin' ? h + this.html : this.html + h; } });
const run = f => vm.runInContext(fs.readFileSync(path.join(DOCS, f), 'utf8'), ctx);
win.LexCore = { app: {}, esc, fmt: n => String(n), fmtDate: d => d, citeCounts() {}, loadScriptOnce: f => { loaded.push(f); try { run(f); return Promise.resolve(); } catch (e) { return Promise.reject(e); } } };
const ctx = vm.createContext({ window: win, document: {}, location: { hash: '' }, history: {}, URLSearchParams, console });
run('app-guidance.js');
const { mountRef, _test: T } = win.LexGuidance;

(async () => {
  await win.LexCore.loadScriptOnce('data/guidance-court.js');
  const R = win.GD_COURT.rows, by = n => R.find(r => r[10].startsWith(n));
  // each ruling names its outcome, links the opinion on this site, and labels the AI-written note
  for (const r of R) {
    const h = T.courtRow(r);
    assert(/fr-chip rt-[vp]"/.test(h) && !/undefined|\bNaN\b|null/.test(h), r[10]);
    assert(/href="#\/(case|circuit|district-court|appeals)\//.test(h), r[10]);
    assert.equal(/class="dc-ai"/.test(h), !!(r[13] || r[14]), r[10]);
  }
  assert.equal(T.courtName('ca6'), '6th Cir.');
  assert.deepEqual([T.issued('2010'), T.issued('2018-02'), T.issued('2015-07-22'), T.issued('')], ['issued 2010', 'issued February 2018', 'issued 2015-07-22', '']);
  // a document on the guidance page carries the mark and the court's sentence; its neighbour does not
  await win.LexCore.loadScriptOnce('data/guidance/index.js');
  const I = win.GD_INDEX, sc = by('Gonzales v. Oregon'), i = I.rows.findIndex(r => r[0] === sc[3]);
  const marked = T.row(I.rows[i], I, win.GD_COURT);
  assert(marked.includes('Held unlawful by a court (2006)') && marked.includes('#/case/2005/04-623') && marked.includes(esc(sc[12])));
  assert(!T.row(I.rows[i + 1], I, win.GD_COURT).includes('by a court'));
  assert(!T.row(I.rows[i], I, null).includes('by a court'));          // the page still works when the rulings can't be loaded
  // the box: rulings first, then documents; rulings alone; neither
  const both = el(); await mountRef(both, 'c:21:1306');
  assert(!both.hidden && both.html.indexOf('Guidance set aside in court (1)') < both.html.indexOf('Agency guidance ('), 'rulings come first');
  assert(both.html.includes('Agency guidance ('));
  const alone = el(); await mountRef(alone, 'u:42:1395dd');
  assert(!alone.hidden && alone.html.includes('Texas v. Becerra') && !alone.html.includes('Agency guidance ('));
  const none = el(); await mountRef(none, 'u:1:1');
  assert(none.hidden && !none.html);
  console.log(`guidance-court: ${R.length} rulings ok`);
})().catch(e => { console.error(e); process.exit(1); });
