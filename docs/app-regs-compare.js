/* Statutes > state regulations > compare states: one subject, every state's own rules on it, and any two read side by side.
   Loaded by app-state-regs.js. Routes: #/code/regs/compare (subjects),
   #/code/regs/compare?topic=<id>[&a=<st>.<rule>&b=<st>.<rule>] (rule: its place in the state's list)
   Data: data/state-regs-topics.json, built by scripts/build_state_regs_topics.py from scripts/state_regs_topics.txt.
   A rule there is [chapter, heading, sections] or, for part of a chapter, [chapter, heading, sections, first, last]. */
(function () {
  const C = window.LexCore, { app, esc, fmt } = C, K = window.LexStateRegs.kit;
  const HOME = K.ROOT + '/compare', SHOWN = 4;
  const topics = () => K.json(window.lcUrl('data/state-regs-topics.json'));
  const bar = (...x) => K.crumbs(`<a href="${K.ROOT}">State regulations</a>`, ...x);
  const few = n => `${fmt(n)} section${n === 1 ? '' : 's'}`;
  // what to call a rule: a chapter, one section, or a run of sections
  const name = (I, r) => r.length < 4 ? `${I.ch} ${r[0]}` : r[3] === r[4] ? `${I.sec}${r[3]}` : `${I.sec}${r[3]} to ${r[4]}`;
  const link = (st, I, r) => `<a href="${K.href(st, r[0], r[3])}"><b>${esc(name(I, r))}</b>${esc(r[1])}</a>${r[2] > 1 ? ` <em>${few(r[2])}</em>` : ''}`;

  function subjects(X, D, head) {
    const groups = new Map();
    D.topics.forEach(t => groups.has(t.group) ? groups.get(t.group).push(t) : groups.set(t.group, [t]));
    app.innerHTML = `<div class="fade-in">${head(bar('<span>Compare states</span>'), 'Compare states',
      `Pick a subject to see which rules govern it in each state, then read two states side by side.`)}
      <section class="section code-body">${[...groups].map(([g, ts]) => `<h2>${esc(g)}</h2><div class="code-titles rc-topics">${ts.map(t => {
        const n = Object.keys(t.st).filter(s => X[s]).length;
        return `<a class="code-title" href="${HOME}?topic=${t.id}"><span>${esc(t.name)}</span><em>${n} state${n === 1 ? '' : 's'}</em></a>`;
      }).join('')}</div>`).join('')}</section></div>`;
  }

  function subject(X, D, t, params, head) {
    const states = Object.keys(X).sort((a, b) => X[a].state.localeCompare(X[b].state)), have = states.filter(s => t.st[s]), none = states.filter(s => !t.st[s]);
    const read = (v, d) => { const [s, i] = (v || '').split('.'); return t.st[s] && X[s] ? [s, t.st[s][+i || 0] ? +i || 0 : 0] : [d, 0]; };
    const pick = [read(params.get('a'), have[0]), read(params.get('b'), have[1] || have[0])];
    app.innerHTML = `<div class="fade-in">${head(bar(`<a href="${HOME}">Compare states</a>`, `<span>${esc(t.name)}</span>`), esc(t.name),
      `The rules that govern this subject in ${fmt(have.length)} state${have.length === 1 ? '' : 's'}. Read any two together below.`)}
      <section class="section code-body">
        <table class="rc-states"><tbody>${have.map(s => {
          const li = r => `<li>${link(s, X[s], r)}</li>`, R = t.st[s];
          return `<tr><th scope="row">${esc(X[s].state)}</th><td><ul>${R.slice(0, SHOWN).map(li).join('')}</ul>${R.length > SHOWN ? `<details><summary>${fmt(R.length - SHOWN)} more</summary><ul>${R.slice(SHOWN).map(li).join('')}</ul></details>` : ''}</td></tr>`;
        }).join('')}</tbody></table>
        ${none.length ? `<p class="rc-none">No separate rules found in the code for ${esc(none.map(s => X[s].state).join(', '))}. A statute, or a rule under another heading, may cover the subject there.</p>` : ''}
        <h2 id="rc-read">Read side by side</h2>
        <div class="seg rc-side" role="group" aria-label="State shown"><button type="button" class="on" data-side="0"></button><button type="button" data-side="1"></button></div>
        <div class="rc-two" data-on="0">${[0, 1].map(i => `<div class="rc-col" data-col="${i}"><div class="rc-pick">
          <select class="input" data-k="st" aria-label="${i ? 'Second' : 'First'} state">${have.map(s => `<option value="${s}">${esc(X[s].state)}</option>`).join('')}</select>
          <select class="input" data-k="rule" aria-label="Rule"></select><select class="input" data-k="sec" aria-label="Section"></select><a data-k="open">Open the full chapter</a></div>
          <div class="rc-text usc-text" tabindex="0"></div></div>`).join('')}</div>
        <p class="attrib">Text: ${have.map(s => `<a href="${esc(X[s].home)}" target="_blank" rel="noopener">${esc(X[s].by)}</a>`).join('; ')}. Not the official editions: check the official source before relying on a rule. Subjects were chosen for this site from each state's own headings and may miss a related rule.</p>
      </section></div>`;
    const two = app.querySelector('.rc-two'), side = app.querySelector('.rc-side');
    side.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; two.dataset.on = b.dataset.side; side.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b)); });
    two.querySelectorAll('.rc-col').forEach(col => column(col, +col.dataset.col));

    function column(col, i) {
      const el = k => col.querySelector(`[data-k="${k}"]`), text = col.querySelector('.rc-text');
      let turn = 0;
      const keep = () => { const q = `${HOME}?topic=${t.id}&a=${pick[0].join('.')}&b=${pick[1].join('.')}`; if (location.hash !== q) history.replaceState(null, '', q); };
      const rules = () => {
        const [st, n] = pick[i], I = X[st];
        side.children[i].textContent = I.state;
        el('st').value = st;
        el('rule').innerHTML = t.st[st].map((r, j) => `<option value="${j}">${esc(`${name(I, r)} ${r[1]}`)}</option>`).join('');
        el('rule').value = n; el('rule').hidden = t.st[st].length < 2;
      };
      const load = () => {
        const [st, n] = pick[i], I = X[st], r = t.st[st][n], mine = ++turn;
        text.innerHTML = '<p class="muted-line" role="status"><span class="spinner sm"></span> Loading…</p>';
        el('sec').hidden = true; el('open').href = K.href(st, r[0], r[3]);
        el('open').textContent = r.length < 4 ? 'Open this chapter on its own page' : 'Open in the full chapter';
        const stale = () => mine !== turn || !col.isConnected, sorry = e => { if (!stale()) text.innerHTML = `<p class="muted-line">${esc(e.message === 'missing' ? 'That chapter is not here.' : e.message)}</p>`; };
        K.data(st, I, 'ch/' + K.file(r[0])).then(M => {
          if (stale()) return;
          const from = r[3] ? M.s.findIndex(x => x[0] === r[3]) : 0, to = r[4] ? M.s.findIndex(x => x[0] === r[4]) : M.s.length - 1;
          const S = M.s.slice(Math.max(from, 0), to + 1), want = new Set(S.map(x => x[0])), meta = new Map(S.map(x => [x[0], x])), last = S.length ? S[S.length - 1][2] : 0;
          if (!S.length || !M.n) { text.innerHTML = '<p class="muted-line">No sections in force.</p>'; return; }
          const sec = el('sec'); sec.hidden = S.length < 2;
          sec.innerHTML = S.map((x, j) => `<option value="${j}">${esc(`${I.sec}${x[0]} ${x[1]}`)}</option>`).join('');
          const show = (pg, at) => K.data(st, I, `tx/${K.file(r[0])}.${pg}`).then(P => {
            if (stale()) return;
            text.innerHTML = P.filter(p => want.has(p[0])).map(([num, a, b, notes]) => {
              const m = meta.get(num);
              return `${m[4] ? `<h2 class="cfr-sub">${esc(m[4])}</h2>` : ''}<h3 class="cfr-sec${m[3] ? ' sr-gone' : ''}" data-n="${esc(num)}"><a href="${K.href(st, r[0], num)}">${esc(I.sec)}${esc(num)}</a> ${esc(m[1])}</h3>${K.items(st, I, r[0], b)}`
                + (a.length ? `<p class="usc-b sr-note"><b>Authority:</b> ${K.say(st, a)}</p>` : '');
            }).join('') + (pg < last ? '<button type="button" class="btn btn-ghost">Later sections →</button>' : '');
            const h = at && [...text.querySelectorAll('h3[data-n]')].find(x => x.dataset.n === at);
            text.scrollTop = h ? h.offsetTop - text.offsetTop - 8 : 0;
            const more = text.querySelector(':scope > button');
            if (more) more.addEventListener('click', () => { const j = S.findIndex(x => x[2] === pg + 1); sec.value = j; show(pg + 1); });
          }).catch(sorry);
          sec.onchange = () => { const x = S[+sec.value]; show(x[2], x[0]); };
          show(S[0][2]);
        }).catch(sorry);
      };
      el('st').addEventListener('change', e => { pick[i] = [e.target.value, 0]; keep(); rules(); load(); });
      el('rule').addEventListener('change', e => { pick[i][1] = +e.target.value; keep(); load(); });
      rules(); load();
    }
  }

  window.LexRegsCompare = (params, head) => Promise.all([K.index(), topics()]).then(([X, D]) => {
    const t = D.topics.find(x => x.id === params.get('topic'));
    t ? subject(X, D, t, params, head) : subjects(X, D, head);
  }).catch(K.fail);
})();
