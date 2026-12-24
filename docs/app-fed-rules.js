/* Statutes > Court rules: federal local rules and jury instructions. Called by app-code.js for #/code/local-rules and #/code/jury.
   Routes: #/code/local-rules (every federal court's rules page), #/code/local-rules/ca11|ca10|ca6[/<FRAP number>] (Eleventh, Tenth and Sixth Circuit Rules),
           #/code/jury (jury instructions by circuit), #/code/jury/ca11/civil|criminal[/<number>] (Eleventh Circuit pattern instructions).
   Data: data/fed-rules/index.js (FED_RULES), ca11-<part>.js (FED_RULES_TEXT[part]), ca10-rules.js and ca6-rules.js (FED_RULES_TEXT['ca10-rules'], ['ca6-rules']). Built by scripts/build_federal_rules.py
   from the courts' own sites (PLANS/federal-local-rules.md). */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt } = C;
  const LR = '#/code/local-rules', JI = '#/code/jury';
  const load = (name, get) => { const v = get(); return v ? Promise.resolve(v) : C.loadScriptOnce(window.lcUrl(`data/fed-rules/${name}.js`)).then(get); };
  const index = () => load('index', () => window.FED_RULES);
  const text = part => load('ca11-' + part, () => (window.FED_RULES_TEXT || {})[part]);
  const rulesText = court => court === 'ca11' ? text('rules') : load(`${court}-rules`, () => (window.FED_RULES_TEXT || {})[`${court}-rules`]);
  /* The circuits whose rules are read here: the route, the name, the citation form and what a row's third field says. */
  const CIRCUITS = {
    ca11: { short: '11th', name: 'Eleventh Circuit', cite: '11th Cir. R.', who: 'U.S. Court of Appeals for the Eleventh Circuit', rev: (R, r) => `Last revised ${month(r[2])}` },
    ca10: { short: '10th', name: 'Tenth Circuit', cite: '10th Cir. R.', who: 'U.S. Court of Appeals for the Tenth Circuit',
      rev: (R, r) => r[2] ? `Changed from the ${R.previous.effective.slice(0, 4)} rules: ${esc(r[2])}` : `No change of substance from the ${R.previous.effective.slice(0, 4)} rules` },
    ca6: { short: '6th', name: 'Sixth Circuit', cite: '6 Cir. R.', who: 'U.S. Court of Appeals for the Sixth Circuit', head: /^(6 Cir\. (?:R\.|I\.O\.P\.) \S+) (.*)/, count: n => `${fmt(n)} rules and procedures`,
      what: r => esc(r[2]) + (r.am ? ' · amended' : '') + (r.pr ? ' · changes proposed' : ''),
      rev: (R, r) => [r[0] && R.amended.groups.includes(r[0]) ? `Amended ${day(R.amended.date)} (${out(R.amended.notice, 'court’s notice')})` : `Rules last amended ${day(R.effective)}`,
        `internal operating procedures last amended ${day(R.iop)}`].join('; ') + (r[0] && R.proposed.groups.includes(r[0]) ? `. Changes proposed ${day(R.proposed.date)}, comments due ${day(R.proposed.comments_due)}: ${out(R.proposed.notice, 'court’s notice')}` : '') },
  };
  const partOf = (kind, id) => kind === 'civil' ? 'civil' : id[0] === 'O' ? `criminal-o${Math.floor(parseInt(id.slice(1), 10) / 25)}` : 'criminal-general';
  const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const month = d => `${MON[+d.slice(5, 7) - 1]} ${d.slice(0, 4)}`;
  const day = d => C.fmtDate(d);
  const out = (url, label) => `<a href="${esc(url)}" target="_blank" rel="noopener">${label} ↗</a>`;
  const crumbs = (...x) => ['<a href="#/code">Statutes</a>', ...x].join('<span>/</span>');
  const checked = X => `<p class="asof">Last checked ${day(X.checked)}</p>`;
  const plural = (n, w) => `${fmt(n)} ${w}${n === 1 ? '' : 's'}`;
  const title = t => { document.title = `${t} · Lex Constitutio`; };
  const search = (id, q, hint, label) => `<div class="code-search"><input type="search" class="input" id="${id}" value="${esc(q || '')}" placeholder="${hint}" aria-label="${label}"></div><p class="muted-line" id="${id}-n" aria-live="polite"></p>`;
  const listed = x => x.length < 3 ? x.join(' and ') : `${x.slice(0, -1).join(', ')} and ${x[x.length - 1]}`;
  const wordsOf = q => q.toLowerCase().split(/[^a-z0-9.§]+/).filter(Boolean);

  /* Filters the rows of a list as you type: groups with a match open, the rest go. Clearing the box puts the list back. */
  function mountFilter(id, noun) {
    const box = document.getElementById(id), note = document.getElementById(id + '-n');
    const groups = [...app.querySelectorAll('details[data-g]')], was = groups.map(g => g.open);
    const run = () => {
      const w = wordsOf(box.value); let n = 0;
      groups.forEach((g, i) => {
        const whole = w.length && w.every(x => g.dataset.g.includes(x)); let k = 0;
        g.querySelectorAll('li[data-t]').forEach(li => { const on = !w.length || whole || w.every(x => li.dataset.t.includes(x)); li.hidden = !on; k += on; });
        g.hidden = !k; g.open = w.length ? k > 0 : was[i]; n += k;
      });
      const extra = app.querySelector('[data-unfiltered]'); if (extra) extra.hidden = w.length > 0;
      note.textContent = !w.length ? '' : n ? `${plural(n, noun)} match${n === 1 ? 'es' : ''}` : `No ${noun} matches. Try fewer words.`;
    };
    box.addEventListener('input', run);
    if (box.value) run();
  }
  const group = (label, count, rows, open) => `<details class="code-node" data-g="${esc(label.toLowerCase())}"${open ? ' open' : ''}><summary><span class="h">${esc(label)}</span><em>${count}</em></summary><div class="code-kids"><ul class="code-leaves">${rows}</ul></div></details>`;
  const card = (href, mark, name, note) => `<a class="code-title" href="${href}"><b class="code-num-long">${mark}</b><span>${name}</span><em>${note}</em></a>`;

  /* ------------------------------------------------------------ #/code/local-rules */
  function viewCourts(X, params, head) {
    const districts = X.courts.reduce((a, c) => a + c[4].length, 0);
    const row = ([, name, url, ok], sub) => `<li data-t="${esc((name + ' ' + sub).toLowerCase())}"><a href="${esc(url)}" target="_blank" rel="noopener">${esc(name)} ↗</a>${ok ? '' : '<em title="Opens the court’s front page; look there for its local rules">court’s front page</em>'}</li>`;
    title('Federal local rules');
    app.innerHTML = `<div class="fade-in">${head(crumbs('<span>Local rules</span>'), 'Federal local rules',
      `Find the local rules of all ${X.courts.length} federal courts of appeals and ${districts} district courts, and read the ${listed(Object.keys(CIRCUITS).filter(c => X[c]).map(c => CIRCUITS[c].name + '’s'))} here.`, checked(X))}
      <section class="section code-body">
        <div class="code-titles" data-unfiltered>${Object.keys(CIRCUITS).filter(c => X[c]).map(c => { const R = rulesOf(X, c); return card(`${LR}/${c}`, CIRCUITS[c].short, `${CIRCUITS[c].name} Rules`, `${CIRCUITS[c].count ? CIRCUITS[c].count(R.rows.reduce((a, r) => a + r[4], 0)) : plural(R.rows.reduce((a, r) => a + r[4], 0), 'rule')} · ${inForce(R).split(';')[0]}`); }).join('')}</div>
        ${search('fr-q', params.get('q'), 'A state, district or circuit', 'Find a court')}
        ${X.courts.map(c => group(c[1], c[4].length ? plural(c[4].length, 'district') : 'court of appeals',
          row([c[0], `${c[1]} court of appeals`, c[2], c[3]], c[1]) + c[4].map(d => row([d[0], `${d[1]}`, d[2], d[3]], c[1] + ' district')).join(''))).join('')}
        <p class="muted-line"><span>Links open each court’s own site. The national rules are in <a href="#/code/28a">federal court rules</a>.</span></p>
      </section></div>`;
    mountFilter('fr-q', 'court');
  }

  /* ------------------------------------------------------------ text with links */
  function linker(links) {
    const keys = Object.keys(links || {}).sort((a, b) => b.length - a.length);
    if (!keys.length) return esc;
    const rx = new RegExp(keys.map(k => esc(k).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|'), 'g');
    const to = new Map(keys.map(k => [esc(k), links[k]]));
    return t => esc(t).replace(rx, (m, at, all) => /\d/.test(all[at + m.length] || '') ? m : `<a href="${esc(to.get(m))}">${m}</a>`);
  }
  const body = (blocks, links, headTag) => {
    const say = linker(links);
    return blocks.map(b => b.startsWith('# ') ? headTag(b.slice(2)) : b.startsWith('> ') ? `<p class="usc-b sr-d1">${say(b.slice(2))}</p>` : `<p class="usc-b">${say(b)}</p>`).join('');
  };
  const pager = (prev, next) => `<div class="code-pager">${prev ? `<a class="btn btn-ghost" href="${prev[0]}">← ${prev[1]}</a>` : '<span></span>'}${next ? `<a class="btn btn-ghost" href="${next[0]}">${next[1]} →</a>` : '<span></span>'}</div>`;

  /* ------------------------------------------------------------ #/code/local-rules/<circuit>[/<n>] */
  const rulesOf = (X, c) => c === 'ca11' ? X.ca11.rules : X[c];
  /* Rules published ahead of their date say so until then: the earlier year's rules still govern. */
  const live = R => R.effective <= new Date().toLocaleDateString('en-CA');   // the reader's own date, as YYYY-MM-DD
  const inForce = R => live(R) ? `in effect ${day(R.effective)}` : `take effect ${day(R.effective)}; until then the court’s earlier rules apply`;
  const rulesCredit = (c, R) => `<p class="attrib">Text: ${out(R.home, CIRCUITS[c].who)}, rules ${live(R) ? '' : 'that '}${inForce(R)}. This is not the official copy: check the court’s before filing.</p>`;
  function viewRules(X, c, params, head) {
    const K = CIRCUITS[c], R = rulesOf(X, c), n = R.rows.reduce((a, r) => a + r[4], 0), moved = R.transferred || {};
    title(`${K.name} Rules`);
    if (R.amended) R.rows.forEach(r => { r.am = R.amended.groups.includes(r[0]); r.pr = R.proposed.groups.includes(r[0]); });
    const what = r => K.what ? K.what(r) : moved[r[0]] ? esc(moved[r[0]]) : r[4] ? plural(r[4], 'rule') : c === 'ca11' ? 'procedures' : 'one rule';
    const rows = R.rows.map(r => `<li data-t="${esc(('rule ' + r[0] + ' ' + r[1]).toLowerCase())}"><a href="${LR}/${c}/${r[0]}"><b>${r[0]}</b> <span>${esc(r[1])}</span></a><em>${what(r)}${R.previous && r[2] ? ' · changed' : ''}</em></li>`).join('');
    const intro = c === 'ca6' ? `Read the ${K.name}’s rules and internal operating procedures, numbered to match the Federal Rules of Appellate Procedure. The court amended ${esc(R.amended.rules)} on ${day(R.amended.date)}, and on ${day(R.proposed.date)} it proposed changes to ${esc(R.proposed.rules)}, with comments due ${day(R.proposed.comments_due)}; the text here is the rules in force.`
      : c === 'ca11' ? `Read the ${K.name}’s rules and internal operating procedures, numbered to match the Federal Rules of Appellate Procedure.`
      : `Read the ${K.name}’s rules, numbered to match the Federal Rules of Appellate Procedure. The ones marked changed differ from the ${R.previous.effective.slice(0, 4)} rules.`;
    app.innerHTML = `<div class="fade-in">${head(crumbs(`<a href="${LR}">Local rules</a>`, `<span>${K.name}</span>`), `${K.name} Rules`, intro, `<p class="asof">${inForce(R).replace(/^./, x => x.toUpperCase())}</p>`)}
      <section class="section code-body">${search('fr-q', params.get('q'), 'A rule number or subject, such as 28 or briefs', 'Find a rule')}
        ${group('Rules by subject', plural(R.rows.length, 'subject'), rows, true)}
        <p class="muted-line"><span>${out(R.url, c === 'ca11' ? 'The court’s PDF, with its addenda and forms' : c === 'ca6' ? 'The court’s PDF, with the federal rules and its guide to electronic filing' : 'The court’s PDF, with its forms, appendices and plans')}${R.memo ? ` · ${out(R.memo, 'Clerk’s memo on the changes')}` : ''}${R.amended ? ` · ${out(R.amended.notice, `Notice of the ${day(R.amended.date)} amendments`)} · ${out(R.proposed.notice, `Proposed changes, ${day(R.proposed.date)}`)}` : ''}${R.previous ? ` · ${out(R.previous.rules, `${R.previous.effective.slice(0, 4)} rules${live(R) ? '' : ', in force now'}`)}` : ''}</span></p>${rulesCredit(c, R)}</section></div>`;
    mountFilter('fr-q', 'subject');
  }
  function viewRule(X, c, n, head) {
    const K = CIRCUITS[c], R = rulesOf(X, c), at = R.rows.findIndex(r => r[0] === n);
    if (at < 0) throw new Error(`The ${K.name} has no rule under that number.`);
    const r = R.rows[at], P = i => R.rows[i] && [`${LR}/${c}/${R.rows[i][0]}`, `Rule ${R.rows[i][0]}`];
    const moved = (R.transferred || {})[n], heading = K.head || new RegExp(`^(${K.cite.replace(/\./g, '\\.')} \\S+) (.*)`), set = (R.sets || {})[n];
    return rulesText(c).then(T => {
      const D = T[n];
      title(`${K.cite} ${n}: ${r[1]}`);
      return () => {
        app.innerHTML = `<div class="fade-in code-sec">${head(crumbs(`<a href="${LR}">Local rules</a>`, `<a href="${LR}/${c}">${K.name}</a>`, `<span>Rule ${n}</span>`),
          `<span class="code-cite">${set ? `${K.name} rules ${n}–${+n + 99}` : `${K.name} rules under Fed. R. App. P. ${n}`}</span>${esc(r[1])}`, '')}
          <section class="section" style="padding-top:20px">
            <p class="muted-line"><span>${K.rev(R, r)}${set ? '' : ` · <a href="#/code/28a/App-${n}">Federal rule ${n}</a>`} · ${out(`${R.url}#page=${r[3]}`, 'Court’s PDF')}</span></p>
            ${moved ? `<p>${esc(moved)}.</p>` : `<div class="usc-text">${body(D.x, D.l, h => { const m = heading.exec(h); return m ? `<h2 class="cfr-sec"><span class="cfr-anchor">${esc(m[1])}</span> ${esc(m[2])}</h2>` : `<h2 class="cfr-sub">${esc(h)}</h2>`; })}</div>`}
            ${pager(P(at - 1), P(at + 1))}${rulesCredit(c, R)}
          </section></div>`;
      };
    });
  }

  /* ------------------------------------------------------------ #/code/jury */
  const NAME = { civil: 'Civil', criminal: 'Criminal' };
  function viewJury(X, head) {
    const name = Object.fromEntries(X.courts.map(c => [c[0], c[1]]));
    const K = k => card(`${JI}/ca11/${k}`, '11th', `${NAME[k]} pattern instructions`, `${fmt(X.ca11[k].n)} instructions · last change ${day(X.ca11[k].last)}`);
    title('Jury instructions');
    app.innerHTML = `<div class="fade-in">${head(crumbs('<span>Jury instructions</span>'), 'Federal jury instructions',
      'Read the Eleventh Circuit’s pattern instructions, and find the set each other circuit uses.', checked(X))}
      <section class="section code-body"><div class="code-titles">${K('civil')}${K('criminal')}</div>
        <div class="fj-list">${X.jury.map(([c, kinds, links, note]) => `<div class="fj-row"><b>${esc(name[c])}</b><div><p>${links.length ? links.map(l => out(l[1], esc(l[0]))).join(' · ') : '<span class="none">None found</span>'}${kinds ? ` <em>${esc(kinds)}</em>` : ''}</p><p class="n">${esc(note)}</p></div></div>`).join('')}</div>
        <p class="attrib">Links open each court’s own site.</p></section></div>`;
  }

  /* ------------------------------------------------------------ #/code/jury/ca11/<kind>[/<id>] */
  const juryCredit = (X, K) => `<p class="attrib">Text: ${out(X.ca11.home, 'Judicial Council of the U.S. Eleventh Judicial Circuit')}, as revised through ${day(K.last)}. The Council’s approval of these instructions “shall not be construed as an adjudicative approval of the content.” Check the court’s copy before relying on one.</p>`;
  const pdf = (K, r) => `${K.url}#page=${r[2]}`;
  const said = ([d, k]) => `${k === 'n' ? 'added' : 'revised'} ${day(d)}`;
  function viewList(X, kind, params, head) {
    const K = X.ca11[kind];
    title(`Eleventh Circuit ${kind} jury instructions`);
    const row = r => `<li data-t="${esc((r[0] + ' ' + r[1]).toLowerCase())}">${r[4] ? `<a href="${JI}/ca11/${kind}/${r[0]}">` : `<a href="${esc(pdf(K, r))}" target="_blank" rel="noopener">`}<b>${esc(r[0].replace('App', 'App. '))}</b> <span>${esc(r[1])}${r[4] ? '' : ' ↗'}</span></a>${r[3].length ? `<em title="${esc(r[3].map(said).join('; '))}">${r[3][0][1] === 'n' ? 'new' : 'rev.'} ${r[3][0][0].slice(0, 4)}</em>` : ''}</li>`;
    const all = K.secs.flatMap(s => s[1]), latest = all.filter(r => r[3].length && r[3][0][0] === K.last), linked = K.n - K.full;
    app.innerHTML = `<div class="fade-in">${head(crumbs(`<a href="${JI}">Jury instructions</a>`, `<span>Eleventh Circuit ${kind}</span>`), `Eleventh Circuit ${kind} jury instructions`,
      `${linked ? `Read ${fmt(K.full)} of the court’s ${fmt(K.n)} pattern instructions here with their annotations; the others open in the court’s PDF (↗).` : `Read all ${fmt(K.n)} of the court’s pattern instructions, with their annotations.`}`, `<p class="asof">Revised through ${day(K.last)}</p>`)}
      <section class="section code-body">
        <div class="seg" role="group" aria-label="Kind of case">${['civil', 'criminal'].map(k => `<a href="${JI}/ca11/${k}"${k === kind ? ' class="on" aria-current="page"' : ''}>${NAME[k]}</a>`).join('')}</div>
        ${search('fj-q', params.get('q'), kind === 'civil' ? 'Words from a title, such as excessive force' : 'Words from a title or a statute, such as 922(g)', 'Find an instruction')}
        ${latest.length ? `<div data-unfiltered><details class="code-node"><summary><span class="h">Latest changes, ${day(K.last)}</span><em>${plural(latest.length, 'instruction')}</em></summary><div class="code-kids"><ul class="code-leaves">${latest.map(row).join('')}</ul></div></details></div>` : ''}
        ${K.secs.map(s => group(s[0], fmt(s[1].length), s[1].map(row).join(''))).join('')}
        ${juryCredit(X, K)}</section></div>`;
    mountFilter('fj-q', 'instruction');
  }
  function viewInstruction(X, kind, id, head) {
    const K = X.ca11[kind], all = K.secs.flatMap(s => s[1].map(r => [s[0], r])), at = all.findIndex(x => x[1][0].toLowerCase() === id.toLowerCase());
    if (at < 0) throw new Error('There is no instruction with that number.');
    const [sec, r] = all[at];
    const P = step => { let i = at + step; while (all[i] && !all[i][1][4]) i += step; return all[i] && [`${JI}/ca11/${kind}/${all[i][1][0]}`, esc(all[i][1][0].replace('App', 'Appendix '))]; };
    const dates = r[3].length ? r[3].map(said).join('; ').replace(/^./, c => c.toUpperCase()) : `No change listed since the ${esc(K.edition[1])}`;
    return (r[4] ? text(partOf(kind, r[0])) : Promise.resolve({})).then(T => () => {
      const D = T[r[0]], sub = h => `<h3 class="cfr-sec">${esc(h)}</h3>`, short = r[0].replace('App', 'Appendix ');
      title(`${short} ${r[1]} · Jury instructions`);
      app.innerHTML = `<div class="fade-in code-sec">${head(crumbs(`<a href="${JI}">Jury instructions</a>`, `<a href="${JI}/ca11/${kind}">Eleventh Circuit ${kind}</a>`, `<span>${esc(short)}</span>`),
        `<span class="code-cite">Eleventh Circuit ${kind} pattern instruction ${esc(short)}</span>${esc(r[1])}`, '')}
        <section class="section" style="padding-top:20px">
          <p class="muted-line"><span>${esc(sec)} · ${dates} · ${out(pdf(K, r), `Court’s PDF, page ${r[2]}`)}</span></p>
          ${D ? `<div class="usc-text fj-text">${body(D.x, D.l, sub)}${D.a.length ? `<h2 class="cfr-sub">Annotations and comments</h2><div class="fj-notes">${body(D.a, D.l, sub)}</div>` : ''}</div>`
            : `<p>This instruction can be read in ${out(pdf(K, r), 'the court’s PDF')}.</p>`}
          ${pager(P(-1), P(1))}${juryCredit(X, K)}
        </section></div>`;
    });
  }

  const fail = e => { app.innerHTML = `<div class="prose"><h1>Couldn’t open this page</h1><p>${esc(e.message || 'Try again in a moment.')}</p><p><a href="${LR}">Federal local rules</a> · <a href="${JI}">Jury instructions</a></p></div>`; };
  window.LexFedRules = function (seg, params, head) {
    const hash = location.hash, here = f => { if (location.hash === hash) f(); };
    return index().then(X => {
      if (location.hash !== hash) return;
      const [, t, court, a, b] = seg.map(decodeURIComponent);
      if (court && !(court === 'ca11' || t === 'local-rules' && CIRCUITS[court] && X[court])) throw new Error('That court’s text isn’t here yet.');
      if (t === 'local-rules') return !court ? viewCourts(X, params, head) : !a ? viewRules(X, court, params, head) : viewRule(X, court, a, head).then(here);
      if (!court) return viewJury(X, head);
      if (!NAME[a]) { location.replace(JI); return; }
      return b ? viewInstruction(X, a, b, head).then(here) : viewList(X, a, params, head);
    }).catch(e => here(() => fail(e)));
  };
})();
