/* Case previews on case links (roadmap A1).

   Hovering a link to a Supreme Court case anywhere on the site (search results, citing lists, doctrine pages, case lists,
   article pages) shows a small card: the case name, court, citation and year, a short statement of the holding with its
   source (supremecourt.gov, Oyez, the U.S. Reports syllabus or headnotes, or a labelled AI-generated brief), and the
   citator flag with a reminder that no flag does not mean good law. When there is no summary, the card gives
   the description later courts repeat most (app-described.js). Courts of appeals decisions get a card with that and their flag;
   state and district court decisions one with the court, the citation and the clauses they turn on.
   The opinion reader keeps its own cards
   (app-opinion.js). Links to a U.S. Code section, a clause of the Constitution or a doctrine page get a card too: what it is
   and its opening words (data/prev/, scripts/build_link_previews.py: the most-cited sections; doctrines-index.js). Only on devices with a mouse: on touch screens a tap still opens the link.
   Data: the case list already in memory (data/scotus.js) or data/caseindex.js, then data/casesum/<decade>.js for the
   summary (scripts/build_case_index.py); flags from LexFlags (app-flags.js). */
(function () {
  'use strict';
  if (!window.matchMedia || !matchMedia('(hover: hover) and (pointer: fine)').matches) return;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const scripts = {};
  const loadScript = src => scripts[src] || (scripts[src] = new Promise((res, rej) => {
    const s = document.createElement('script'); s.src = window.lcUrl(src);
    s.onload = () => res(); s.onerror = () => { delete scripts[src]; rej(new Error('load ' + src)); };
    document.body.appendChild(s);
  }));

  // name, citation and year: from the full case list when a page already loaded it, otherwise from the search index
  let rowMap = null;
  function caseRow(id) {
    const S = window.SCOTUS;
    if (S && S.cases) {
      const c = S.cases.find(x => x.id === id);
      if (c) return Promise.resolve({ n: c.n, cit: window.LexCore.usCit(c), y: +String(c.y || c.t || '').slice(0, 4) || 0 });
    }
    const fromIndex = () => {
      if (!rowMap) rowMap = new Map((window.CASE_INDEX.n || []).map(r => [r[0], r]));
      const r = rowMap.get(id);
      return r ? { n: r[1], cit: r[7] || r[2] || '', y: r[3] || 0, decs: window.CASE_INDEX.decs } : null;
    };
    return (window.CASE_INDEX ? Promise.resolve() : loadScript('data/caseindex.js')).then(fromIndex);
  }
  // the summary with its source, strongest first: the Court's own holding, Oyez, the reporter's syllabus or headnotes, an AI brief
  const RANK = [['Holding', 'supremecourt.gov'], ['Summary', 'Oyez'], ['Ruling', 'Oyez'], ['Syllabus'], ['Headnotes'], ['Holding', 'Opinion of the Court (its own words)'], ['Judgment'], ['Holding', 'AI-generated brief'], ['The question']];
  function summary(id, y) {
    const d = Math.floor(y / 10) * 10;
    if (!y) return Promise.resolve(null);
    return loadScript(`data/casesum/${d}.js`).catch(() => {}).then(() => {
      const B = (window.CASESUM || {})[id];
      if (!B || !B.length) return null;
      for (const [lab, src] of RANK) { const b = B.find(x => x[0] === lab && (!src || x[1] === src)); if (b) return b; }
      return null;
    });
  }
  // what later courts say the case held or is cited for: used when there is no summary, only the question or the judgment, or
  // reporter's headnotes for a case that several courts describe the same way
  const describedTop = (id, folder) => window.LexCore.loadScriptOnce('app-described.js').then(() => window.LexDescribed.top(id, folder)).catch(() => null);
  function best(id, y) {
    return summary(id, y).then(b => {
      const thin = !b || b[0] === 'The question' || b[0] === 'Judgment';
      if (!thin && b[0] !== 'Headnotes') return b;
      return describedTop(id, 'described').then(d => d && (thin || d[1] > 2) ? ['Described by later courts', d[2], d[0]] : b);
    });
  }
  const short = (t, n) => t.length > n ? t.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : t;
  const tidy = t => String(t || '').replace(/^(Yes|No)[.,;:]\s+/, '').replace(/^A case in which the Court (held|decided|ruled|found|concluded)\s+/i, 'The Court $1 ');
  function srcLabel(b) {
    const ai = /AI-generated/.test(b[1]);
    const lab = b[0] === 'The question' ? 'Question' : b[0];
    return `<span class="cpv-src${ai ? ' cpv-ai' : ''}">${esc(lab)} · ${esc(ai ? 'AI-generated, may contain errors' : b[1])}</span>`;
  }

  const cache = new Map();
  function cardHtml(id) {
    if (cache.has(id)) return cache.get(id);
    const p = Promise.all([caseRow(id), window.LexFlags ? LexFlags.flags().catch(() => null) : null]).then(([r]) => {
      if (!r) return '';
      return best(id, r.y).then(b => {
        const k = window.LexFlags ? LexFlags.flagOf(id) : '';
        const F = k && LexFlags.FLAG[k];
        const flag = F ? `<p class="cpv-flag"><span class="lcf lcf-${k}" aria-hidden="true"></span><b>${esc(F[0])}.</b> ${esc(F[1])}</p>` : '';
        return `<b class="cpv-n">${esc(r.n)}</b><div class="cpv-m">Supreme Court${r.cit ? ' · ' + esc(r.cit) : ''}${r.y ? ' · ' + esc(r.y) : ''}</div>
          ${flag}${b ? `<p class="cpv-s">${srcLabel(b)}${esc(short(tidy(b[2]), 260))}</p>` : ''}
          <p class="cpv-note">${F ? '' : 'No citator flag. '}Flags are computed from later Supreme Court opinions only; no flag does not mean the case is still good law.</p>`;
      });
    }).catch(() => '');
    cache.set(id, p);
    return p;
  }

  const ORD = { 1: 'First', 2: 'Second', 3: 'Third', 4: 'Fourth', 5: 'Fifth', 6: 'Sixth', 7: 'Seventh', 8: 'Eighth', 9: 'Ninth', 10: 'Tenth', 11: 'Eleventh' };
  // am14s1 -> Fourteenth Amendment, a1s8c3 -> Art. I, § 8, cl. 3 (the clause ids of the state and circuit lists)
  const ORD2 = { ...ORD, 12: 'Twelfth', 13: 'Thirteenth', 14: 'Fourteenth', 15: 'Fifteenth', 16: 'Sixteenth', 17: 'Seventeenth', 18: 'Eighteenth', 19: 'Nineteenth' };
  const clauseName = k => {
    let m = /^am(\d+)/.exec(k);
    if (m) return ORD2[m[1]] ? ORD2[m[1]] + ' Amendment' : `Amendment ${m[1]}`;
    m = /^a(\d)(?:s(\d+))?(?:c(\d+))?$/.exec(k);
    return m ? `Art. ${['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII'][m[1]]}${m[2] ? ', § ' + m[2] : ''}${m[3] ? ', cl. ' + m[3] : ''}` : '';
  };
  // the other kinds: [address pattern, how to make the card, what the link at the foot says]
  const once = (file, get) => (get() ? Promise.resolve(get()) : loadScript(`data/${file}.js`).then(get));
  const card = (name, meta, body) => `<b class="cpv-n">${esc(name)}</b><div class="cpv-m">${esc(meta)}</div>${body ? `<p class="cpv-s">${esc(body)}</p>` : ''}`;
  const OTHER = [
    [/^#\/code\/(\d+a?)\/([^/?]+)(?:\/([^/?]+))?$/, (t, k, sub) => once('prev/usc-' + t, () => window['PREV_usc_' + t]).then(D => {
      const r = D[k];
      if (!r) return '';
      const part = String(sub || '').replace(/[()]/g, ' ').trim().split(/[\s-]+/)[0], text = part && r[3] && r[3][part];
      return card(r[0], `${t} U.S.C. § ${k}${text ? `(${part})` : ''}${r[1] ? ' · ' + r[1] : ''}`, text || r[2]);
    }), 'Open the section'],
    [/^#\/code\/cfr\/(\d+)\/([\w-]+)(?:\?(?:[^#]*&)?s=([^&#]+))?/, (t, part, s) => loadScript(`https://statutes.lexconstitutio.com/cfr/part/${t}/${part}.js`).then(() => {
      const P = (window.CFR_P || {})[`${t}/${part}`], of = P && P.h ? `Part ${part}: ${P.h}` : '';
      if (!P) return '';
      const e = s && (P.s || []).find(x => x[0] === s);
      return e ? card(String(e[1]).replace(/\.$/, ''), `${t} C.F.R. § ${s}`, of) : card(P.h || `Part ${part}`, `${t} C.F.R. part ${part}`, `${(P.s || []).length} sections`);
    }), 'Open the regulation'],
    [/^#\/circuit\/(ca\w+)\/(\d{4})\/(\w+)$/, (court, y, id) => Promise.all([describedTop(`${court}/${y}/${id}`, 'described-cir'),
      loadScript(window.LexCore.bulkUrl(`ccit/${court}-${y}.js`)).catch(() => {}),
      court === 'cadc' ? once('ddc/ids', () => window.DDC_IDS).catch(() => []) : []]).then(([d, , trial]) => {
      const c = (window.CCIT || {})[id], f = c && c.s && c.f && c.f[0], k = f && { r: c.p ? 'p' : 'r', o: 'o', y: 'y' }[c.s];
      if (!d && !k) return '';
      const w = trial.includes(+id) ? 'U.S. District Court, District of Columbia' : court === 'cadc' ? 'D.C. Circuit' : court === 'cafc' ? 'Federal Circuit' : ORD[court.slice(2)] ? ORD[court.slice(2)] + ' Circuit' : 'Court of appeals';
      return `<b class="cpv-n">${w}, ${y}</b>${k ? `<p class="cpv-flag"><span class="lcf lcf-${k}" aria-hidden="true"></span><b>${esc(f[2])}.</b></p>` : ''}
        ${d ? `<p class="cpv-s"><span class="cpv-src">Described by later courts · ${esc(d[2])}</span>${esc(short(d[0], 260))}</p>` : ''}
        ${k ? '' : '<p class="cpv-note">No flag does not mean the case is still good law.</p>'}`;
    }), 'Open the decision'],
    [/^#\/appeals\/([\w.-]+)(?:\/(\d+))?/, (k, i) => window.LexCore.loadScriptOnce('app-older.js').then(() => window.LexOlder.at(k)).then(L => {
      const r = L[(+i || 1) - 1], d = r && r[5][0];
      return r ? `<b class="cpv-n">${esc(r[0])}</b><div class="cpv-m">${esc(r[1])} · ${esc(k.replace(/-/g, ' '))} · ${r[2].slice(0, 4)}</div>
        ${d ? `<p class="cpv-s"><span class="cpv-src">Described by later courts · ${d[1] > 1 ? `${d[1]} decisions` : esc([d[2][0][0], d[2][0][1]].filter(Boolean).join(' '))}</span>${esc(short(d[0], 260))}</p>` : ''}
        <p class="cpv-note">The opinion isn’t on this site. Check that the decision is still good law.</p>` : '';
    }), 'See how later courts describe it'],
    [/^#\/state-court\/(\w+)\/(\d{4})\/(\w+)/, (st, y, id) => {
      const key = `${st}-${y.slice(0, 3)}0`, bulk = (dir, glob) => window[glob] && window[glob][key] ? Promise.resolve() : loadScript(`${window.LexCore.bulkUrl(`${dir}/${key}.js`)}?v=${window.LC_VER || ''}`);
      window.STATE_IX = window.STATE_IX || {};
      return Promise.all([window.LexCore.loadData('state-courts', 'STATE_COURTS'), bulk('state-court-index', 'STATE_IX'), bulk('state-treat', 'STATE_TREAT').catch(() => {})]).then(([D]) => {
        const e = (window.STATE_IX[key] || []).find(x => String(x.i) === id), o = D.courts[st];
        if (!e || !o) return '';
        const t = ((window.STATE_TREAT || {})[key] || {})[id], k = t && t[0] !== 'g' ? t[0] : '';
        const on = [...new Set((e.k || []).map(clauseName).filter(Boolean))].slice(0, 3);
        return `<b class="cpv-n">${esc(e.n)}</b><div class="cpv-m">${esc([o.name, e.c, y].filter(Boolean).join(' · '))}</div>
          ${k ? `<p class="cpv-flag"><span class="lcf lcf-${k}" aria-hidden="true"></span><b>${esc(t[1])}.</b></p>` : ''}
          ${on.length ? `<p class="cpv-s"><span class="cpv-src">U.S. Constitution</span>${esc(on.join('; '))}</p>` : ''}
          ${k ? '' : '<p class="cpv-note">No flag does not mean the case is still good law.</p>'}`;
      });
    }, 'Open the decision'],
    [/^#\/district-court\/(\w+)\/(\d{4})\/(\w+)$/, (k, y, id) => window.LexCore.loadScriptOnce('app-district.js').then(() => window.LexDistrict.find(k, y, id)).then(e => {
      if (!e) return '';
      const on = [...new Set((e.k || []).map(clauseName).filter(Boolean))].slice(0, 3), L = e.ap || [], out = L.length === 1 && L[0][4];
      return `<b class="cpv-n">${esc(e.n)}</b><div class="cpv-m">${esc(['U.S. District Court, District of Columbia', e.c, y].filter(Boolean).join(' · '))}</div>
        ${on.length ? `<p class="cpv-s"><span class="cpv-src">U.S. Constitution</span>${esc(on.join('; '))}</p>` : ''}
        <p class="cpv-note">${L.length ? `The D.C. Circuit ruled in this case${out ? ': ' + esc(out) : ''}. ` : ''}Not binding on other judges.</p>`;
    }), 'Open the decision'],
    [/^#\/corner\/constitution\?c=([\w-]+)$/, id => once('prev/clause', () => window.PREV_clause).then(D => D[id] ? card(...D[id]) : ''), 'Open the clause'],
    [/^#\/doctrines\/([\w-]+)$/, id => once('doctrines-index', () => window.DOCTRINES_INDEX).then(X => { const d = X.d.find(x => x[0] === id); return d ? card(d[1], 'Doctrine', d[3]) : ''; }), 'Open the doctrine page']
  ];
  const other = href => { for (const [re, make, go] of OTHER) { const m = re.exec(href); if (m) return { go, card: () => { if (!cache.has(href)) cache.set(href, make(...m.slice(1).map(x => x && decodeURIComponent(x))).catch(() => '')); return cache.get(href); } }; } return null; };

  let pop = null, showT = 0, hideT = 0, cur = null;
  function ensure() {
    if (pop) return pop;
    pop = document.createElement('div'); pop.className = 'op-pop cpv'; pop.hidden = true; pop.setAttribute('role', 'tooltip');
    pop.addEventListener('mouseenter', () => clearTimeout(hideT));
    pop.addEventListener('mouseleave', () => hide(200));
    document.body.appendChild(pop);
    return pop;
  }
  function hide(ms) { clearTimeout(showT); clearTimeout(hideT); hideT = setTimeout(() => { if (pop) pop.hidden = true; cur = null; }, ms || 0); }
  function place(a) {
    const r = a.getBoundingClientRect(), w = Math.min(360, innerWidth - 16);
    pop.style.width = w + 'px';
    const h = pop.offsetHeight;
    const left = Math.max(8, Math.min(r.left, innerWidth - w - 8));
    const top = r.bottom + 6 + h < innerHeight ? r.bottom + 6 : Math.max(8, r.top - h - 6);
    pop.style.left = left + scrollX + 'px'; pop.style.top = top + scrollY + 'px';
  }
  const idOf = a => { try { return decodeURIComponent(a.getAttribute('href').slice(7).split('?')[0].split('#')[0]); } catch (e) { return ''; } };
  const here = () => { const m = /^#\/case\/([^?]+)/.exec(location.hash); try { return m ? decodeURIComponent(m[1]) : ''; } catch (e) { return ''; } };
  // links that get a card: any case link in the page body, except the opinion reader's own (it has its cards), tabs and
  // buttons, and links to the case already open
  function target(el) {
    const a = el && el.closest && el.closest('a[href^="#/case/"], a[href^="#/circuit/ca"], a[href^="#/appeals/"], a[href^="#/state-court/"], a[href^="#/district-court/"], a[href^="#/code/"], a[href^="#/corner/constitution?c="], a[href^="#/doctrines/"]');
    if (!a || !a.closest('#app') || a.closest('.op-reader, .op-pop, .subtabs, .seg, .case-tabs, [role="tablist"], .btn, nav, .cpv-off, .crumbs, .code-pn, .code-toc, .code-leaves')) return null;
    const href = a.getAttribute('href');
    if (!href.startsWith('#/case/')) return other(href) && !location.hash.startsWith(href) && a.textContent.length < 90 ? a : null;   // a long link already says it
    const id = idOf(a);
    return id && id !== here() ? a : null;
  }
  document.addEventListener('mouseover', e => {
    const a = target(e.target);
    if (!a) return;
    if (a === cur) { clearTimeout(hideT); return; }
    clearTimeout(showT);
    showT = setTimeout(() => {
      const id = idOf(a), href = a.getAttribute('href'), o = other(href);
      cur = a;
      (o ? o.card() : cardHtml(id)).then(h => {
        if (cur !== a || !h || !a.isConnected) return;
        ensure(); clearTimeout(hideT);
        pop.innerHTML = h + `<a class="cpv-go" href="${esc(o ? href : '#/case/' + id)}">${o ? o.go : 'Open the case'} →</a>`;
        pop.hidden = false; place(a);
      });
    }, 350);
  });
  document.addEventListener('mouseout', e => {
    const a = target(e.target);
    if (!a || (e.relatedTarget && a.contains(e.relatedTarget))) return;
    clearTimeout(showT);
    if (cur === a) hide(250); else cur = null;
  });
  window.addEventListener('hashchange', () => hide());
  document.addEventListener('keydown', e => { if (e.key === 'Escape') hide(); });
  window.addEventListener('scroll', () => { if (pop && !pop.hidden) hide(); }, { passive: true });
})();
