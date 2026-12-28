/* The parts of ops/DESIGN.md a script can check: stylesheets and the site's own words keep clear of the stock look. */
const fs = require('fs'), assert = require('assert');
const D = 'docs/', read = f => fs.readFileSync(D + f, 'utf8');
const css = fs.readdirSync(D).filter(f => /^styles.*\.css$/.test(f) && !/print/.test(f));
const js = fs.readdirSync(D).filter(f => /^(app.*|site-menu)\.js$/.test(f));
const bad = [];
const scan = (f, s, rules) => s.split('\n').forEach((l, i) => { for (const [why, re, ok] of rules) if (re.test(l) && !(ok && ok.test(l))) bad.push(`${D}${f}:${i + 1}: ${why}: ${l.trim().slice(0, 140)}`); });
const strip = s => s.replace(/\/\*[\s\S]*?\*\//g, m => m.replace(/[^\n]/g, ' '));

for (const f of css) scan(f, strip(read(f)), [
  ['capital labels', /text-transform:\s*uppercase/],
  ['spaced letters', /letter-spacing:\s*0?\.\d/],
  // stripes show "in part" and "no data"; masks fade a scrolling row; the PDF viewer has a loading shimmer
  ['gradient', /gradient\(/, /repeating-linear-gradient|mask-image|pdf-shimmer|\.cit-dp i/],
  ['corner over 3px (use var(--r))', /border-radius:\s*(?:[4-9]|\d\d+)px/],
  ['pill', /border-radius:\s*(?:99+|\d{3,})px/],
  ['blurred glass', /backdrop-filter/],
  ['lift on hover', /:hover[^{]*\{[^}]*transform:\s*(?:translate|scale)/],
  ['shadow on something that is not floating', /box-shadow:\s*0 \d+px/],
  ['old palette', /#(?:f7f6f2|9a3b1e)\b/i],
]);
const words = /\b(?:seamless(?:ly)?|delve|unlock the|dive into|dive deeper|effortless(?:ly)?|at your fingertips|cutting-edge|game-chang\w+|in one place|hiccup|oops)\b/i;
for (const f of js) scan(f, strip(read(f)), [
  ['arrow at the end of a link', /[a-z.’”)] →<\/(?:a|button|b|span)>/, /st-ends/],
  ['stock phrase', words, /^\s*\/\//],
  ['capital labels', /text-transform:\s*uppercase/],
  ['corner over 3px', /border-radius:\s*(?:[4-9]|\d\d+)px/],
  ['class from the old look', /class="[^"]*\b(?:eyebrow|hero|feature)\b[^"]*"/],
]);
const index = read('index.html');
assert(!/fonts\.(?:googleapis|gstatic)\.com/.test(index), 'index.html asks another company for fonts');
for (const m of read('styles.css').matchAll(/url\(["']?(fonts\/[^"')]+)/g)) assert(fs.existsSync(D + m[1]), 'missing font ' + m[1]);
if (bad.length) { console.error(bad.join('\n') + `\n${bad.length} against ops/DESIGN.md`); process.exit(1); }
console.log(`style-rules: ok (${css.length} stylesheets, ${js.length} scripts)`);
