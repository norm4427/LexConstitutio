// Article writer export (docs/app-writer-export.js): pages with each footnote starting on the page that cites it, long notes
// running on to the next page, headings kept with the next line, the cover's contents, text the PDF fonts can draw, and the
// Word file's parts and zip. Uses the vendored pdf-lib. Run: node tests/article-writer-export.cjs
const assert = require('node:assert/strict');
const zlib = require('node:zlib');
global.window = { addEventListener() {} };
window.PDFLib = require('../docs/vendor/pdf-lib/pdf-lib.min.js');
require('../docs/app-writer-export.js');
const X = window.LexWriterExport._test;

const words = n => Array.from({ length: n }, (_, i) => ['state', 'standing', 'injury', 'sovereign', 'interest', 'the', 'Court'][i % 7]).join(' ');
const blocks = [{ k: 'h2', runs: [{ t: 'I. Introduction' }] }], notes = {};
let n = 0;
for (let p = 0; p < 10; p++) {
  blocks.push({ k: 'p', runs: [{ t: '\t' + words(70) }, { ref: ++n }, { t: ' ' + words(50) + '.' }, { ref: ++n }] });
  notes[n - 1] = [{ t: 'See', i: true }, { t: ' ' }, { t: 'Massachusetts v. EPA', i: true }, { t: ', 549 U.S. 497, 518 (2007).' }];
  notes[n] = p === 2 ? [{ t: words(700) }] : [{ t: 'Id.', i: true }, { t: ' at 520. ' + words(20 + p * 5) }];
  if (p === 5) blocks.push({ k: 'h3', runs: [{ t: 'A. Parens Patriae' }] });
}

(async () => {
  const o = { cover: true, anon: false, author: 'A Student', authorNote: 'J.D. Candidate, 2027.', abstract: words(100), title: 'Special Solicitude After United States v. Texas' };
  const out = await X.pdf({ blocks, notes }, o);
  const L = out.layout, H = X.PAGE.h - 2 * X.PAGE.m;
  assert.ok(L.pages.length >= 5, 'pages: ' + L.pages.length);
  const doc = await window.PDFLib.PDFDocument.load(out.bytes);
  assert.equal(doc.getPageCount(), L.pages.length + 1);   // the cover and the text
  assert.equal(doc.getTitle(), o.title);
  for (const p of L.pages) {
    const refs = p.body.flatMap(l => l.words.flatMap(w => w.segs.filter(s => s.ref && !s.label).map(s => s.ref)));
    for (const r of refs) assert.ok(p.notes.some(l => !l.cont && l.words[0].segs[0].label === String(r)), `note ${r} starts on page ${p.num}`);
    const bottom = Math.max(0, ...p.body.map(l => l.y + l.lead));
    if (p.notes.length) assert.ok(bottom <= p.sepY, `text above the notes on page ${p.num}`);
    if (p.notes.length) assert.ok(p.notes[p.notes.length - 1].y + p.notes[p.notes.length - 1].lead <= H + 0.01, `notes inside page ${p.num}`);
    // a heading is never the last line of a page
    const last = p.body[p.body.length - 1];
    if (p !== L.pages[L.pages.length - 1]) assert.ok(!last.keep, `heading at the foot of page ${p.num}`);
  }
  // the 700-word note runs on: some page's notes begin with its continuation
  assert.ok(L.pages.some(p => p.notes.length && p.notes[0].cont));
  // contents: the headings and the pages they fall on
  assert.deepEqual(L.toc.map(t => t[0]), ['I. Introduction', 'A. Parens Patriae']);
  assert.equal(L.toc[0][2], 1);
  assert.ok(L.cover && L.cover.notes.length === 1);   // the starred note on the author's name

  // characters the standard fonts can't draw
  assert.equal(X.winAnsi('a\u00A0b\u2011c\u200Bd\ttab §5 “q” — Erdős Ł'), 'a b-cd tab §5 “q” — Erdos ?');

  // the Word file: a zip whose parts parse, with the footnotes in footnotes.xml and the starred note first
  const files = X.docxParts({ blocks, notes }, o);
  const names = files.map(f => f[0]);
  for (const need of ['[Content_Types].xml', 'word/document.xml', 'word/footnotes.xml', 'word/styles.xml', 'word/footer1.xml']) assert.ok(names.includes(need), need);
  const fn = files.find(f => f[0] === 'word/footnotes.xml')[1], body = files.find(f => f[0] === 'word/document.xml')[1];
  assert.equal((fn.match(/<w:footnote w:id="\d+">/g) || []).length, n + 1);
  assert.match(fn, /<w:footnote w:id="1"><w:p><w:pPr><w:pStyle w:val="FootnoteText"\/><\/w:pPr><w:r><w:rPr><w:rStyle w:val="FootnoteReference"\/><\/w:rPr><w:t>\*<\/w:t>/);
  assert.equal((body.match(/<w:footnoteReference w:id="\d+"\/>/g) || []).length, n);
  assert.match(body, /UNITED STATES v\. TEXAS/);
  assert.match(body, / TOC \\o "1-2"/);
  const z = X.zip(files);
  assert.equal(z.readUInt32LE ? z.readUInt32LE(0) : new DataView(z.buffer).getUint32(0, true), 0x04034b50);
  const enc = new TextEncoder();
  assert.equal(X.crc32(enc.encode('hello')), zlib.crc32('hello'));
  // the central directory lists every part
  const dv = new DataView(z.buffer), eocd = z.length - 22;
  assert.equal(dv.getUint32(eocd, true), 0x06054b50);
  assert.equal(dv.getUint16(eocd + 10, true), files.length);
  console.log('article-writer-export: ok');
})().catch(e => { console.error(e); process.exit(1); });
