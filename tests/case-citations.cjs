#!/usr/bin/env node
/* Case names and citations in Bluebook form (docs/app-bluebook.js): people by surname, firms and places whole. */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm'), assert = require('assert');
const ctx = { document: { addEventListener() {} }, addEventListener() {}, navigator: {}, console };
ctx.window = ctx;
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(__dirname, '../docs/app-bluebook.js'), 'utf8'), ctx);
const { caseName, build } = ctx.LexCite;
for (const [raw, name, own] of [
  ['United States v. Hernando Javier Vergara', 'United States v. Vergara'], ['United States v. Alfredo Aguilar, Jr.', 'United States v. Aguilar'], ['Alex Azar II v. Loretta E. Lynch', 'Azar v. Lynch'],
  ['Adrian De Leon v. State', 'De Leon v. State'], ['Lisa Jones v. Anna St. John', 'Jones v. St. John'], ['Juan Aguilar Lamberto v. State', 'Aguilar Lamberto v. State'], ['Jose Angel Renteria-Garcia v. State', 'Renteria-Garcia v. State'],
  ['Philip Morris USA v. Williams', 'Philip Morris USA v. Williams'], ['National Labor Relations Board v. Noel Canning', 'NLRB v. Noel Canning'], ['United States v. Halsey, Stuart & Co., Inc. et al.', 'United States v. Halsey, Stuart & Co.'],
  ['Metcalf & Eddy v. Mitchell, Administratrix', 'Metcalf & Eddy v. Mitchell'], ['Michael H. v. Gerald D.', 'Michael H. v. Gerald D.'], ['In re Kayla G.', 'In re Kayla G.'], ['Mary Ann Van Ness v. Cornelius P. Van Ness', 'Van Ness v. Van Ness'],
  ['Steven Cole v. State of Indiana (mem. dec.)', 'Cole v. State', 'Indiana'], ['Steven Cole v. State of Indiana', 'Cole v. Indiana'], ['The People of the State of California v. Ann Lee', 'People v. Lee', 'California'],
  ['Massachusetts v. Environmental Protection Agency', 'Massachusetts v. EPA'], ['Highway J Citizens Grp. v. U.S. Dep\'t of Transp.', 'Highway J Citizens Grp. v. U.S. Dep\'t of Transp.']
]) assert.equal(caseName(raw, own), name, raw);
assert.equal(caseName('United States v. Hamza Kolsuz', '', true), 'United States v. Kolsuz');
assert.equal(caseName('United States v. De Aquino', '', true), 'United States v. De Aquino');
assert.equal(caseName('United States v. Wong Kim Ark'), 'United States v. Wong Kim Ark');
const text = o => (build(o) || {}).text;
assert.equal(text({ name: 'State v. Cole', own: 'Texas', cite: '475 S.W.3d 784', court: 'Tex. Crim. App.', date: '2014-11-26', pin: '790' }), 'State v. Cole, 475 S.W.3d 784, 790 (Tex. Crim. App. 2014)');
assert.equal(text({ name: 'People v. Taylor', own: 'California', cite: '47 Cal. 4th 850', court: '', date: '2009-12-24' }), 'People v. Taylor, 47 Cal. 4th 850 (2009)');
assert.equal(text({ name: 'Lochner v. New York', cite: '198 U.S. 45', date: '1905-04-17' }), 'Lochner v. New York, 198 U.S. 45 (1905)');
console.log('case citations: ok');
