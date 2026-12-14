/* Citator-style features for case pages (scripts/build_citator.py, build_issues.py).
   - A treatment flag (red / orange / yellow / green) computed from later Supreme Court majority opinions, with the citing
     sentence quoted verbatim as the reason. It is computed, not editorial, and says so.
   - A "Later decisions citing this case" list, sortable by depth of discussion or date, with each citation's treatment label.
   - "Legal issues" chips from the Supreme Court Database issue codes, linking to #/issue/<code> lists of cases.
   Hooks: app.js calls LexCitator.mountCase() from renderCase and LexCitator.renderIssue() from the #/issue route. */
(function () {
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n).toLocaleString('en-US');
  const scripts = {};
  const loadScript = src => scripts[src] || (scripts[src] = new Promise((res, rej) => {
    const s = document.createElement('script'); s.src = src; s.onload = () => res(); s.onerror = () => { delete scripts[src]; rej(new Error('load ' + src)); };
    document.body.appendChild(s);
  }));
  const data = (name, glob) => window[glob] ? Promise.resolve(window[glob]) : loadScript(`data/${name}.js?v=${window.LC_VER || ''}`).then(() => window[glob]);
  const LABELS = { o: 'Overruling language', l: 'Limited or superseded', q: 'Questioned', d: 'Distinguished', f: 'Followed or reaffirmed', c: 'Cited' };
  const STATUS = { r: ['red', 'Overruled'], o: ['orange', 'Limited'], y: ['yellow', 'Questioned'], g: ['green', 'Cited positively'] };
  const cap1 = s => s ? s.charAt(0).toUpperCase() + s.slice(1) : s;
  const nameOf = (byId, id) => { const k = byId.get(id); return k ? k.n : ''; };
  const link = (byId, id) => { const k = byId.get(id); return k ? `<a href="#/case/${esc(id)}">${esc(k.n)}</a>` : esc(id); };

  function loadCitator(year) {
    return data('citator-index', 'CITATOR_INDEX').catch(() => []).then(ix => (ix || []).includes(String(year)) ? loadScript(`data/citator/${year}.js?v=${window.LC_VER || ''}`).catch(() => {}) : null)
      .then(() => (window.CITATOR || {}));
  }

  function quote(q) { return q ? `<blockquote class="cit-quote">${/^…/.test(q) ? '' : '“'}${esc(q)}${/…$/.test(q) ? '' : '”'}</blockquote>` : ''; }

  function flagHtml(c, rec, byId, O) {
    // earliest overruling first, so the flag names the decision that did it (Plessy: Brown 1954, not Bob Jones 1983)
    const pairs = ((O && O.pairs) || []).filter(p => p.o[0] === c.id).sort((a, b) => (a.y || a.g[3] || 0) - (b.y || b.g[3] || 0));
    let st = rec && rec.s || '', head = '', reasons = '';
    // a green "followed" flag beside a sourced "Repudiated" banner (e.g. Dred Scott) misleads: drop it
    if (st === 'g' && ((O && O.rep) || []).some(r => r.c && r.c[0] === c.id)) st = 'rep';
    const first = rec && rec.f && rec.f[0];
    const cite = (id, y) => `${link(byId, id)} (${esc(y)})`;
    if (st === 'r' && pairs.length) {
      const p = pairs[0];
      head = `${p.p ? 'Overruled in part' : 'Overruled'}${p.g[0] ? ' by ' : ' by '}${esc(p.g[1])} (${esc(p.g[3] || p.y)})${pairs.length > 1 ? ` and ${pairs.length - 1} more` : ''}`;
      const q = (rec.l || []).find(r => r[0] === p.g[0] && r[3] === 'o' && r[4]);
      reasons = `<p class="cit-why">${pairs.map(x => `${x.p ? 'In part' : 'In full'}: ${x.g[0] ? `<a href="#/case/${esc(x.g[0])}">${esc(x.g[1])}</a>` : esc(x.g[1])} (${esc(x.g[3] || x.y)})`).join('; ')}. This status comes from the verified overruled-precedents list (<a href="#/overruled">see the list and its sources</a>).</p>` + (q ? `<p class="cit-why-h">The overruling opinion says:</p>${quote(q[4])}` : '');
    } else if (st === 'o' || st === 'y') {
      const lab = { o: 'Possible overruling language in', l: 'Possible limiting treatment in', q: 'Possible criticism in' }[first[0]] || 'Questioned in';
      head = `${lab} ${nameOf(byId, first[1])} (${first[2]})${rec.f.length > 1 ? ` and ${rec.f.length - 1} more` : ''}`;
      reasons = rec.f.map(f => `<p class="cit-why-h">${esc(LABELS[f[0]])} — ${cite(f[1], f[2])}, majority opinion:</p>${quote(f[3])}`).join('');
    } else if (st === 'g') {
      head = `Followed or reaffirmed in ${fmt(rec.p)} later decision${rec.p === 1 ? '' : 's'}`;
      const pos = (rec.l || []).filter(r => r[3] === 'f' && r[4]).sort((a, b) => b[2] - a[2] || b[1] - a[1]).slice(0, 2);
      reasons = pos.map(r => `<p class="cit-why-h">${cite(r[0], r[1])}, majority opinion:</p>${quote(r[4])}`).join('');
    } else if (st === 'rep') {
      head = 'Later treatment (see the Repudiated note above)';
      st = 'n';
    } else if (rec && rec.n) {
      head = 'No treatment signal found';
      st = 'n';
    } else return '';
    const depth = rec && rec.dp ? `<span class="cit-depth" title="Later decisions that mention this case in four or more sentences">Discussed in depth in ${fmt(rec.dp)} later decision${rec.dp === 1 ? '' : 's'}</span>` : '';
    const col = (STATUS[st] || ['gray'])[0];
    return `<div class="cit-flagwrap"><button type="button" class="cit-flag cit-${col}" aria-expanded="false" title="Automated citator signal from later Supreme Court opinions. Click for the passage behind it."><i></i>${esc(head)}<span class="cit-i" aria-hidden="true">?</span></button>${depth}
      <div class="cit-pop" hidden>${reasons || ''}<p class="cit-note"><b>Automated citator signal.</b> This flag is generated by scanning available majority opinions (1791–2025) for treatment terms (such as overruled, limited, questioned, followed, or reaffirmed) near a citation to this case, then checked by an AI model, which can misread a sentence: orange and yellow flags are marked “possible,” so read the quoted passage before relying on one. Red indicates a verified overruling. Green indicates a later majority cited the case positively, not that it remains wholly good law. Dissents and concurrences do not trigger flags, and the few opinions without text on file (some 2020–25 cases) are not read. This is a research aid, not a substitute for KeyCite or Shepard’s.</p></div></div>`;
  }

  function citingHtml(c, rec, byId, sort) {
    const rows = ((rec && rec.l) || []).filter(r => byId.has(r[0]));
    if (!rows.length) return '';
    const cmp = sort === 'date' ? (a, b) => b[1] - a[1] || b[2] - a[2] : sort === 'old' ? (a, b) => a[1] - b[1] || b[2] - a[2] : (a, b) => b[2] - a[2] || b[1] - a[1];
    const sorted = rows.slice().sort(cmp);
    const btn = (k, l) => `<button type="button" data-sort="${k}" class="${sort === k ? 'on' : ''}">${l}</button>`;
    return `<h4>Later decisions citing this case</h4>
      <p class="muted-line" style="font-size:12.5px;margin:0 0 8px">${fmt(rec.n)} later Supreme Court opinion${rec.n === 1 ? '' : 's'} cite${rec.n === 1 ? 's' : ''} this case${rows.length < rec.n ? `; the ${fmt(rows.length)} that discuss it most (and any with a treatment flag) are listed` : ''}. Depth is the number of sentences that mention it. Labels are computed from the majority opinion’s wording.</p>
      <div class="cit-sort"><span>Sort by</span>${btn('depth', 'Depth of discussion')}${btn('date', 'Newest')}${btn('old', 'Oldest')}</div>
      <ul class="cit-list">${sorted.map(r => {
        const k = byId.get(r[0]);
        return `<li class="cit-row"><div class="cit-row-h"><a class="t" href="#/case/${esc(r[0])}">${esc(k.n)}</a> <span class="cit-cite">${esc(k.cit || '')}${r[1] ? ` (${r[1]})` : ''}</span><span class="cit-lab cit-l-${r[3]}">${LABELS[r[3]]}</span><span class="cit-dp" title="Sentences mentioning this case">${r[2]} mention${r[2] === 1 ? '' : 's'}</span></div>${r[4] ? `<details class="cit-det"><summary>Show passage</summary>${quote(r[4])}</details>` : ''}</li>`;
      }).join('')}</ul>`;
  }

  const cleanIssue = s => String(s || '').replace(/\s+Note:\s*prior to.*$/i, '').trim();
  function issuesHtml(c, ISS, topicById) {
    const r = ISS && ISS.c[c.id];
    const chips = [];
    if (r) {
      chips.push(`<a class="cit-chip area" href="#/issue/a${r[0]}" title="Supreme Court Database issue area">${esc(ISS.a[r[0]])}</a>`);
      chips.push(`<a class="cit-chip" href="#/issue/i${r[1]}" title="Supreme Court Database issue code ${r[1]}">${esc(cap1(cleanIssue(ISS.i[r[1]])))}</a>`);
    }
    (c.tg || []).forEach(t => chips.push(`<a class="cit-chip topic" href="#/scotus?tag=${encodeURIComponent(t)}" title="Site topic">${esc((topicById && topicById[t] && topicById[t].name) || t)}</a>`));
    return chips.length ? `<span class="cit-issues-h">Legal issues</span>${chips.join('')}` : '';
  }

  // c: the case; byId: Map of site cases; alive(): false once the user has left the page
  function mountCase(c, byId, alive, topicById) {
    const year = parseInt(String(c.y || '').slice(0, 4), 10);
    const get = id => document.getElementById(id);
    data('issues', 'ISSUES').then(ISS => { const el = get('case-issues'); if (el && alive()) el.innerHTML = issuesHtml(c, ISS, topicById); }).catch(() => {
      const el = get('case-issues'); if (el && alive()) el.innerHTML = issuesHtml(c, null, topicById);
    });
    if (!year) return;
    Promise.all([loadCitator(year), data('overruled', 'OVERRULED').catch(() => null)]).then(([CT, O]) => {
      if (!alive()) return;
      const rec = CT[c.id] || null;
      const fl = get('case-citator');
      if (fl) {
        fl.innerHTML = flagHtml(c, rec, byId, O);
        const b = fl.querySelector('.cit-flag'), pop = fl.querySelector('.cit-pop');
        if (b) b.addEventListener('click', () => { const open = pop.hidden; pop.hidden = !open; b.setAttribute('aria-expanded', String(open)); });
      }
      const el = get('case-citing');
      if (el && rec) {
        let sort = 'depth';
        const draw = () => { el.innerHTML = citingHtml(c, rec, byId, sort); el.querySelectorAll('[data-sort]').forEach(x => x.addEventListener('click', () => { sort = x.dataset.sort; draw(); })); };
        draw();
        el.hidden = !(rec.l && rec.l.length);
      }
    });
  }

  // #/issue/i<code> or #/issue/a<area>: cases coded with that issue, most-cited first
  function renderIssue(app, key, params, S, I, ISS, byId) {
    const kind = key[0], code = key.slice(1);
    const label = kind === 'a' ? ISS.a[code] : cap1(cleanIssue(ISS.i[code]));
    if (!label) { app.innerHTML = '<div class="prose"><h1>Issue not found</h1><p><a href="#/scotus">Back to the Supreme Court</a></p></div>'; return; }
    const ids = Object.keys(ISS.c).filter(id => kind === 'a' ? String(ISS.c[id][0]) === code : String(ISS.c[id][1]) === code && byId.has(id));
    const cases = ids.map(id => byId.get(id)).filter(Boolean).sort((a, b) => ((I.c[b.id] || [0, 0, 0])[2]) - ((I.c[a.id] || [0, 0, 0])[2]) || (b.y || 0) - (a.y || 0));
    const per = 50, page = Math.max(1, parseInt(params.get('page') || '1', 10)), shown = cases.slice(0, page * per);
    let subs = '';
    if (kind === 'a') {
      const cnt = {}; ids.forEach(id => { const i = ISS.c[id][1]; cnt[i] = (cnt[i] || 0) + 1; });
      subs = `<h2>Issues in this area</h2><div class="cit-subs">${Object.keys(cnt).sort((a, b) => cnt[b] - cnt[a]).map(i => `<a class="cit-chip" href="#/issue/i${i}">${esc(cap1(cleanIssue(ISS.i[i])))} <small>${fmt(cnt[i])}</small></a>`).join('')}</div>`;
    }
    const area = kind === 'i' && cases[0] ? ISS.c[cases[0].id][0] : null;
    app.innerHTML = `<div class="fade-in"><div class="article"><div>
      <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a>${area ? `<span>/</span><a href="#/issue/a${area}">${esc(ISS.a[area])}</a>` : ''}</div>
      <h1>${esc(label)}</h1>
      <div class="publine">${kind === 'a' ? 'Issue area' : 'Legal issue'} · ${fmt(cases.length)} Supreme Court case${cases.length === 1 ? '' : 's'}</div>
      <p class="muted-line">Cases the Supreme Court Database codes with this ${kind === 'a' ? 'issue area' : 'issue'}, most cited by later decisions first. These are the Database’s own categories (an open analogue of headnote topics), not West Key Numbers.</p>
      ${subs}
      <h2>Cases</h2>
      <ul class="stat-cases">${shown.map(c => { const m = I.c[c.id]; return `<li><a href="#/case/${esc(c.id)}"><b>${esc(c.n)}</b> <span>${esc(c.cit || '')}${c.y ? ` (${c.y})` : ''}</span></a>${c.ds ? `<p>${esc(c.ds.length > 220 ? c.ds.slice(0, 220).replace(/\s+\S*$/, '') + '…' : c.ds)}</p>` : ''}${m ? `<em>${fmt(m[2])} later citations</em>` : ''}</li>`; }).join('')}</ul>
      ${shown.length < cases.length ? `<a class="btn btn-ghost" href="#/issue/${esc(key)}?page=${page + 1}">Show ${fmt(Math.min(per, cases.length - shown.length))} more</a>` : ''}
      <p class="attrib">Source: ${esc(ISS.src)}.</p>
    </div></div></div>`;
  }

  window.LexCitator = { mountCase, renderIssue };
})();
