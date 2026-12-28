/* The home page's "Next arguments at the Court" always stays: it lists coming days, says "Nothing upcoming" when there are
   none, and does not say so when the calendar failed to load. Run: node tests/home-court.cjs */
const fs = require('fs'), path = require('path'), assert = require('assert');
const app = fs.readFileSync(path.join(__dirname, '..', 'docs', 'app.js'), 'utf8');
const from = app.indexOf('  function mountHomeCourt('), src = app.slice(from, app.indexOf('\n  }\n', from) + 4);
const mount = new Function('esc', 'fmtDate', src + '; return mountHomeCourt;')(String, String);
const show = K => { const el = { isConnected: true, innerHTML: '', remove() { throw new Error('the section was removed'); } }; mount(el, K); return el.innerHTML; };
const past = ['2020-10-05', [['a', 'Old v. Case']]], next = ['2999-10-05', [['b', 'New v. Case']]];

for (const days of [[], [past]]) {
  const html = show({ n: 3, days });
  assert(html.includes('Next arguments at the Court') && html.includes('Nothing upcoming') && !html.includes('Old v. Case'));
}
const some = show({ n: 3, days: [past, next] });
assert(some.includes('New v. Case') && !some.includes('Old v. Case') && !some.includes('Nothing upcoming'));
const failed = show(null);
assert(failed.includes('Next arguments at the Court') && failed.includes('#/docket') && !failed.includes('Nothing upcoming'));
console.log('home page arguments: coming days, none, and a failed load all show correctly');
