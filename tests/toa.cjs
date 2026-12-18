// Citation reading for the table of authorities (docs/app-toa.js): case names before a reporter cite, parallel cites,
// reporter spellings, and the false positives found while checking real opinions.
const assert = require('node:assert/strict');
global.window = {};
require('../docs/app-toa.js');
const { lowerCites, nameBefore, canonRep, ccKey } = window.LexTOA._test;
const one = t => lowerCites(t).map(c => [c.name, c.key, c.paren]);

assert.deepEqual(one('See, e. g., Nash v. Meyer, 54 Idaho 283, 301, 31 P. 2d 273, 280 (1934); State v. Ausplund, 86 Ore. 121, 131–132, 167 P. 1019 (1917).'),
  [['Nash v. Meyer', '31 P.2d 273', '1934'], ['State v. Ausplund', '167 P. 1019', '1917']]);
assert.deepEqual(one('with Planned Parenthood of Ind. & Ky., Inc. v. Box, 991 F. 3d 740 (CA7 2021)'), [['Planned Parenthood of Ind. & Ky., Inc. v. Box', '991 F.3d 740', 'CA7 2021']]);
assert.deepEqual(one('53 Compare Whole Woman\'s Health v. Paxton, 10 F. 4th 430, 440 (CA5 2021)'), [["Whole Woman's Health v. Paxton", '10 F.4th 430', 'CA5 2021']]);
assert.deepEqual(one('Ninth Circuit precedent in Garceau. See Caro v. Calderon, 165 F.3d 1223, 1226 (9th Cir. 1999)'), [['Caro v. Calderon', '165 F.3d 1223', '9th Cir. 1999']]);
assert.deepEqual(one('The Federal Circuit in Bronger v. OPM, 740 F. 2d 1552 (1984)'), [['Bronger v. OPM', '740 F.2d 1552', '1984']]);
assert.deepEqual(one('Compassion in Dying v. Washington, 85 F. 3d 1440 (CA9 1996)'), [['Compassion in Dying v. Washington', '85 F.3d 1440', 'CA9 1996']]);
// old style: parallel cites joined by semicolons, and a name in another clause is not borrowed
assert.deepEqual(one('See Woodward v. Leavitt, 107 Mass. 453, 460; cf. Matter of Cochran, 237 N.Y. 336, 340; 143 N.E. 212; People v. X'),
  [['Woodward v. Leavitt', '107 Mass. 453', ''], ['Matter of Cochran', '143 N.E. 212', '']]);
assert.deepEqual(one('Commonwealth v. Trombetta, 131 Pa. Super. 487, 200 A. 107 (1938)'), [['Commonwealth v. Trombetta', '200 A. 107', '1938']]);
// a state report with no case name before it is not a citation we can name: left out
assert.deepEqual(one('Acts 1890, No. 111, 33 Mass. 152.'), []);
// a federal cite with no name is kept (the case may be on this site)
assert.deepEqual(one('The Fifth Circuit affirmed. 945 F. 3d 265 (2019).'), [['', '945 F.3d 265', '2019']]);
assert.equal(nameBefore('the Court decided ', 18), '');
assert.equal(canonRep('F. Supp. 3d'), 'F. Supp. 3d');
assert.equal(canonRep('N. W. 2d'), 'N.W.2d');
assert.equal(canonRep('Atl.'), 'A.');
assert.equal(ccKey("F. App'x"), 'fappx');
assert.equal(ccKey('F. 4th'), 'f4th');
assert.equal(ccKey('P. 2d'), null);
console.log('toa: all checks passed');
