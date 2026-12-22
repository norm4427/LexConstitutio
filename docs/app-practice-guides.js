/* Learning > Research guides (#/research-guides): practical checklists written for Lex Constitutio (bringing a federal
   constitutional claim, appeals and Supreme Court review, exhaustion, preserving issues for appeal). Each step links the
   statutes, rules, cases and doctrine pages it rests on. Education, not legal advice.
   Route: #/research-guides[/<id>][?preview=1]. A guide whose status is "draft" shows only with ?preview=1, so the owner
   can read drafts at their address while readers never see them. Linked from the Learning menu (site-menu.js) and the Guide.
   Data: data/practice-guides.js (PRACTICE_GUIDES), built by scripts/build_practice_guides.py from data/practice_guides.json,
   which checks every case, section, rule and page link against the site's own data. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc } = C;
  const ROOT = '#/research-guides';
  const RULES = { App: ['Fed. R. App. P.', '28a'], Civil: ['Fed. R. Civ. P.', '28a'], Evid: ['Fed. R. Evid.', '28a'], Crim: ['Fed. R. Crim. P.', '18a'] };
  const FORMS = { '1A': 'Form 1A, notice of appeal from a district court judgment', '1B': 'Form 1B, notice of appeal from an appealable order',
    '4': 'Form 4, affidavit for leave to appeal in forma pauperis' };
  const formUrl = n => `https://www.govinfo.gov/content/pkg/USCODE-2024-title28/html/USCODE-2024-title28-app-federalru-form${n}.htm`;
  const load = () => window.PRACTICE_GUIDES ? Promise.resolve(window.PRACTICE_GUIDES) : C.loadScriptOnce('data/practice-guides.js').then(() => window.PRACTICE_GUIDES);
  const subs = p => p.map(x => `(${esc(x)})`).join('');
  const css = `.pg{max-width:820px;margin:0 auto;padding:0 24px 56px}.pg-draft{margin:18px 0 0;padding:10px 14px;border-radius:8px;background:var(--accent-soft);color:var(--ink);font-size:14px}
.pg-cards{display:grid;gap:14px;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));margin-top:26px}.pg-card{display:block;padding:18px;border:1px solid var(--line);border-radius:10px;background:var(--bg-elev);color:inherit;text-decoration:none}
.pg-card:hover{border-color:var(--accent)}.pg-card b{display:block;font:500 19px/1.25 var(--serif);margin-bottom:6px}.pg-card span{color:var(--ink-2);font-size:14px}.pg-card em{display:block;margin-top:10px;font-style:normal;font-size:12.5px;color:var(--ink-3)}
.pg-scope{color:var(--ink-2);margin:10px 0 0}.pg-steps{list-style:none;counter-reset:pg;padding:0;margin:28px 0 0}.pg-step{counter-increment:pg;position:relative;padding:0 0 26px 46px;border-left:1px solid var(--line);margin-left:15px}
.pg-step:last-child{border-left-color:transparent}.pg-step::before{content:counter(pg);position:absolute;left:-16px;top:-2px;width:31px;height:31px;border-radius:50%;background:var(--bg-sunk);border:1px solid var(--line);display:grid;place-items:center;font-weight:600;font-size:14px}
.pg-step h2{font:500 21px/1.3 var(--serif);margin:0 0 8px}.pg-step p{margin:0 0 10px;line-height:1.6}.pg-check{margin:8px 0 10px;padding:10px 14px 10px 34px;background:var(--bg-sunk);border-radius:8px}.pg-check li{margin:3px 0;list-style:'☐  '}
.pg-see{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:13px;color:var(--ink-3)}.pg-note{font-size:13px;color:var(--ink-3);margin-top:30px;line-height:1.55}.pg-more{margin:6px 0 0;padding-left:20px}`;
  function style() {
    if (document.getElementById('pg-css')) return;
    const s = document.createElement('style'); s.id = 'pg-css'; s.textContent = css; document.head.appendChild(s);
  }

  // [[kind:value]] tokens, already checked by scripts/build_practice_guides.py; text is escaped first
  function render(text, G, preview) {
    return esc(text).replace(/\[\[(\w+):([^\]]*)\]\]/g, (all, kind, val) => {
      const parts = val.split('/');
      if (kind === 'case') {
        const c = G.cases[val];
        return c ? `<a href="#/case/${val}"><i>${esc(c[0])}</i></a>, ${esc(c[1])} (${c[2]})` : all;
      }
      if (kind === 'usc') return `<a href="#/code/${val}">${parts[0]} U.S.C. § ${parts[1]}${subs(parts.slice(2))}</a>`;
      if (kind === 'rule') {
        const [set, n] = parts[0].split('-'), R = RULES[set];
        return R ? `<a href="#/code/${R[1]}/${val}">${R[0]} ${n}${subs(parts.slice(1))}</a>` : all;
      }
      if (kind === 'sct') return `<a href="#/library/book/scotus-rules">Supreme Court Rule ${esc(val)}</a>`;
      if (kind === 'doc') return `<a class="tag" href="#/doctrines/${val}">${esc(G.docs[val] || val)}</a>`;
      if (kind === 'adv') return `<a class="tag" href="#/doctrine/${val}">Advanced: ${esc((G.adv[val] || val).replace(/^[A-Z]\d?\.\s*/, ''))}</a>`;
      if (kind === 'page') {
        const i = val.indexOf('|'); let href = val.slice(0, i);
        if (preview && href.startsWith(ROOT)) href += '?preview=1';
        return `<a href="${href}">${val.slice(i + 1)}</a>`;
      }
      if (kind === 'form') return `<a href="${formUrl(val)}" target="_blank" rel="noopener">Appellate ${esc(FORMS[val] || 'Form ' + val)} ↗</a>`;
      return all;
    });
  }

  const tabs = () => (C.learnTabs ? C.learnTabs('research-guides') : '');
  const crumbs = last => `<div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/learn">Learning</a><span>/</span><a href="#/guide">Guide</a><span>/</span>${last}</div>`;
  const draftNote = '<p class="pg-draft"><b>Draft preview.</b> Readers can’t see this guide yet. It appears on the site once its status in data/practice_guides.json is set to “approved” and the data is rebuilt.</p>';
  const notice = G => `<p class="pg-note">Written for Lex Constitutio as a research aid: education, not legal advice. Rules and deadlines change, and local rules and the facts of a case matter, so read the current text of every rule and statute before relying on it. Statutes and Federal Rules were checked against the U.S. Code (2024 edition, GPO) and the Rules of the Supreme Court (2026) on ${esc(G.checked)}; the Court proposed further rule changes in December 2026.</p>`;

  function viewIndex(G, list, preview) {
    const q = preview ? '?preview=1' : '';
    app.innerHTML = `<div class="fade-in"><div class="page-head">${crumbs('<span>Research guides</span>')}
      <h1>Research guides</h1><p>Step-by-step checklists for practical questions in constitutional litigation, each linking the statutes, rules, cases and doctrine pages behind every step.</p>${tabs()}</div>
      <div class="pg">${list.some(g => g.status !== 'approved') ? draftNote : ''}
      <div class="pg-cards">${list.map(g => `<a class="pg-card" href="${ROOT}/${g.id}${q}"><b>${esc(g.title)}</b><span>${esc(g.tagline)}</span><em>${g.steps.length} steps${g.status !== 'approved' ? ' · draft' : ''}</em></a>`).join('')}</div>
      ${notice(G)}</div></div>`;
  }

  function viewGuide(G, g, preview) {
    const step = s => `<li class="pg-step"><h2>${render(s.t, G, preview)}</h2>
      ${s.p.map(p => `<p>${render(p, G, preview)}</p>`).join('')}
      ${s.check.length ? `<ul class="pg-check">${s.check.map(c => `<li>${render(c, G, preview)}</li>`).join('')}</ul>` : ''}
      ${s.see.length ? `<div class="pg-see">On this site: ${s.see.map(x => render(x, G, preview)).join(' ')}</div>` : ''}</li>`;
    app.innerHTML = `<div class="fade-in"><div class="page-head">${crumbs(`<a href="${ROOT}${preview ? '?preview=1' : ''}">Research guides</a>`)}
      <h1>${esc(g.title)}</h1><p>${esc(g.tagline)}</p>${tabs()}</div>
      <div class="pg">${g.status !== 'approved' ? draftNote : ''}<p class="pg-scope"><b>Covers:</b> ${render(g.scope, G, preview)}</p>
      <ol class="pg-steps">${g.steps.map(step).join('')}</ol>
      ${(g.more || []).length ? `<h3>Also useful</h3><ul class="pg-more">${g.more.map(m => `<li>${render(m, G, preview)}</li>`).join('')}</ul>` : ''}
      ${notice(G)}</div></div>`;
  }

  function view(seg, params) {
    style();
    const preview = params.get('preview') === '1';
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div></div>';
    load().then(G => {
      const list = G.guides.filter(g => g.status === 'approved' || preview);
      const id = seg[1] ? decodeURIComponent(seg[1]) : '';
      const g = id && list.find(x => x.id === id);
      if (!list.length || (id && !g)) {
        app.innerHTML = `<div class="prose"><h1>Page not found</h1><p>There’s nothing here yet. The <a href="#/guide">Guide</a> has the constitutional law topics.</p></div>`;
        return;
      }
      g ? viewGuide(G, g, preview) : viewIndex(G, list, preview);
    }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this section</h1><p>${esc(e.message)}</p></div>`; });
  }

  window.LexPracticeGuides = { view, render };
})();
