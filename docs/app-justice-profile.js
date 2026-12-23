/* Justice profiles (Research Features Roadmap item 12): the sections under a justice's opinions on #/justice/<id>.
   1. Positions by doctrine: the justice's votes in each doctrine page's cases, the share in dissent, the opinions written
      there and, where a doctrine has two camps, which camp the votes supported (AI camp labels, as on the doctrine page's
      Justices view, which counts the same way).
   2. Most-quoted passages: the passages of the justice's own opinions that later Supreme Court opinions quote most often,
      shown in the opinion's own words (the words later opinions quote are highlighted), with a link to the passage.
   3. Later treatment: the justice's opinions for the Court that carry a citator flag (overruled, limited, questioned...).
   Data: data/justice-profiles/<id>.js (scripts/build_justice_profiles.py, which checks every passage against the opinion
   text), the justice's part of votes.js, scotus-lite.js and case_impact.js (data/justice-cases/<id>.js) loaded by the page, and LexFlags (app-flags.js).
   Not yet: interpretive method over time, which waits on the local model's method tags (Roadmap item 11).
   Hook: renderJustice in app.js calls LexJusticeProfile.mount(el, justice, { V, S, I }). */
(function () {
  'use strict';
  const C = window.LexCore;
  const { esc, fmt, hashFor, loadScriptOnce } = C;
  const AI = '<span class="dc-ai" title="AI-generated classification; may contain errors.">AI</span>';
  const HUE = ['var(--ck0)', 'var(--ck1)'];
  const KIND = { majority: 'opinion of the Court', concurrence: 'concurring', dissent: 'dissenting', part: 'concurring in part and dissenting in part' };
  const SHOW = 10;   // doctrine rows before "Show all"
  let caseMap = null, caseSrc = null, src = '';

  function cases(S) {
    if (!caseMap || caseSrc !== S) { caseMap = new Map(((S && S.cases) || []).map(c => [c.id, c])); caseSrc = S; }
    return caseMap;
  }
  const pct = (a, b) => b ? Math.round(100 * a / b) : 0;

  function mount(el, j, ctx) {
    if (!el) return;
    const tk = location.hash;
    el.innerHTML = '<p class="muted-line"><span class="spinner sm"></span> Loading positions by doctrine…</p>';
    loadScriptOnce(`data/justice-profiles/${j.id}.js`)
      .then(() => (window.JUSTICE_PROFILES || {})[j.id] || null, () => null)
      .then(P => { if (location.hash === tk && el.isConnected) render(el, j, ctx, P); });
  }

  function render(el, j, ctx, P) {
    const { V, S, I } = ctx;
    const CM = cases(S);
    const mine = new Set(V.j.map((x, i) => (x[1] === j.id ? i : -1)).filter(i => i >= 0));
    let votes = 0, dis = 0;
    const wroteMaj = [];
    for (const [cid, r] of Object.entries(V.c)) {
      for (const [i, f] of r[2]) if (mine.has(i)) { votes++; if (f === 1) wroteMaj.push(cid); }
      for (const [i] of r[3]) if (mine.has(i)) { votes++; dis++; }
    }
    if (V.n) [votes, dis] = V.n;   // V holds only the cases the justice wrote in
    src = V.src;
    const caseLink = id => { const c = CM.get(id); return c ? `<a class="t" href="#/case/${esc(id)}">${esc(c.n)}</a>` : ''; };
    const caseLi = (id, note) => { const c = CM.get(id); if (!c) return '';
      const m = I && I.c && I.c[id];
      return `<li>${caseLink(id)}<div class="m">${esc(c.cit || '')}${c.y ? ' · ' + esc(c.y) : ''}${m ? ` · ${fmt(m[2])} later citations` : ''}${note || ''}</div></li>`; };
    const parts = [];
    if (P && P.d && P.d.length) parts.push(doctrines(j, P, votes, dis, caseLi));
    if (P && P.q && P.q.length) parts.push(passages(j, P, CM));
    parts.push('<div class="jp-treat" id="jp-treat"></div>');
    el.innerHTML = `<section class="jp">${parts.join('')}</section>`;
    const more = el.querySelector('[data-jp-more]');
    if (more) more.addEventListener('click', () => { el.querySelectorAll('.jp-extra').forEach(x => x.hidden = false); more.remove(); });
    treatment(el.querySelector('#jp-treat'), j, wroteMaj, caseLi);
  }

  /* ---- 1. positions by doctrine */
  function doctrines(j, P, votes, dis, caseLi) {
    const name = j.last || j.name;
    const main = P.d.filter(r => !(P.docs[r[0]] || [])[3]), minor = P.d.filter(r => (P.docs[r[0]] || [])[3]);
    const anyCamp = P.d.some(r => Array.isArray(r[9]) && r[9].reduce((a, b) => a + b, 0) >= 3);
    const bar = (r, meta) => {
      if (!Array.isArray(r[9]) || meta[2].length !== 2) return '<span class="muted-line" style="font-size:12px">–</span>';
      const t = r[9][0] + r[9][1];
      if (t < 3) return `<span class="muted-line" style="font-size:12px">${t ? t + ' sorted vote' + (t === 1 ? '' : 's') + ', too few' : 'no sorted votes'}</span>`;
      return `<span class="dj-bar-w"><span class="dj-bar" role="img" aria-label="${esc(meta[2].map((c, k) => `${c}: ${r[9][k]}`).join(', '))}">${meta[2].map((c, k) => `<i style="flex:${r[9][k]};background:${HUE[k]}"></i>`).join('')}</span><small>${meta[2].map((c, k) => `<span class="jp-camp"><i style="background:${HUE[k]}"></i>${esc(c)} ${r[9][k]}</span>`).join(' ')}</small></span>`;
    };
    const row = (r, extra) => {
      const meta = P.docs[r[0]] || [r[0], '', [], 0];
      const [id, n, nd, wm, wc, wd, top, topc, topd] = r;
      const wrote = [wm ? `${wm} for the Court` : '', wc ? `${wc} concurring` : '', wd ? `${wd} dissent${wd === 1 ? '' : 's'}` : ''].filter(Boolean).join(' · ') || '<span class="muted-line">none</span>';
      return `<details class="dj-d${extra ? ' jp-extra' : ''}"${extra ? ' hidden' : ''}><summary class="dj-row" role="row"><span role="cell"><b>${esc(meta[0])}</b></span><span role="cell">${fmt(n)}</span><span role="cell">${fmt(nd)} <small>(${pct(nd, n)}%)</small></span><span role="cell">${wrote}</span>${anyCamp ? `<span role="cell">${bar(r, meta)}</span>` : ''}</summary>
        <div class="dj-more">
          ${top.length ? `<h4>Wrote for the Court</h4><ul class="mini-list">${top.map(c => caseLi(c)).join('')}</ul>` : ''}
          ${topc.length ? `<h4>Concurring</h4><ul class="mini-list">${topc.map(c => caseLi(c)).join('')}</ul>` : ''}
          ${topd.length ? `<h4>Dissenting</h4><ul class="mini-list">${topd.map(c => caseLi(c)).join('')}</ul>` : ''}
          ${!top.length && !topc.length && !topd.length ? `<p class="muted-line">${esc(name)} wrote no opinion in this doctrine's cases; the votes joined others' opinions.</p>` : ''}
          <p><a href="#/doctrines/${esc(id)}">${esc(meta[0])} doctrine page →</a> · <a href="${esc(hashFor('doctrines/' + id, { by: 'justices' }))}">Every justice's votes on ${esc(meta[0])} →</a></p>
        </div></details>`;
    };
    const head = `<div class="dj-row dj-head" role="row"><span role="columnheader">Doctrine</span><span role="columnheader">Votes</span><span role="columnheader">In dissent</span><span role="columnheader">Wrote</span>${anyCamp ? `<span role="columnheader">Camp ${AI}</span>` : ''}</div>`;
    return `<div class="panel jp-panel"><h4>Positions by doctrine</h4>
      <p class="dc-lede">How ${esc(j.name)} voted in the cases on the site's doctrine pages: ${fmt(main.length)} doctrine${main.length === 1 ? '' : 's'} with at least three votes. Overall, ${pct(dis, votes)}% of ${fmt(votes)} recorded votes were in dissent, a baseline for the “In dissent” column. Open a row for the opinions ${esc(name)} wrote there.</p>
      ${anyCamp ? `<p class="dj-note">Camp: which side of a doctrine's main divide the votes supported, counting only cases sorted into a camp (leading opinions and high-impact cases classified by AI ${AI}). A vote with the majority counts for the case's camp, a dissent for the other. Shown when there are three or more sorted votes.</p>` : ''}
      <div class="dj-table" role="table" aria-label="Votes by doctrine">${head}${main.map((r, k) => row(r, k >= SHOW)).join('')}</div>
      ${main.length > SHOW ? `<p><button type="button" class="btn-link jp-more" data-jp-more>Show all ${fmt(main.length)} doctrines</button></p>` : ''}
      ${minor.length ? `<details class="jp-minor"><summary>Narrower doctrines (${fmt(minor.length)})</summary><div class="dj-table" role="table" aria-label="Votes by narrower doctrine">${head}${minor.map(r => row(r, false)).join('')}</div></details>` : ''}
      <p class="attrib">Votes and opinion authorship: ${esc(src || 'Supreme Court Database (Spaeth et al.) and the Court’s opinions')}. Which cases belong to a doctrine: the doctrine pages (Guide and Advanced lists, case topic tags, Supreme Court Database issue codes). Doctrine pages with many cases count their 400 highest-ranked.</p>
    </div>`;
  }

  /* ---- 2. most-quoted passages */
  function passages(j, P, CM) {
    const card = q => {
      const [id, kind, n, t, qs, qe, cut, pg, oi, oid, chk] = q;
      const c = CM.get(id) || { n: id };
      const m = /^(\d+) U\.S\. (\d+)$/.exec(c.cit || '');
      const cite = esc(window.LexCore.usCit(c)) + (m && pg && String(pg) !== m[2] ? `, ${esc(pg)}` : '') + (c.y ? ` (${esc(c.y)})` : '');
      const body = `${cut & 1 ? '… ' : ''}${esc(t.slice(0, qs))}<mark>${esc(t.slice(qs, qe))}</mark>${esc(t.slice(qe))}${cut & 2 ? ' …' : ''}`;
      const read = oi !== null && oi !== undefined ? hashFor('case/' + id, { tab: 'opinion', op: oi, oid, quote: t }) : '';
      return `<figure class="dv-q${kind === 'majority' ? '' : ' dv-sep'} jp-q"><blockquote>“${body}”</blockquote>
        <figcaption><a href="#/case/${esc(id)}"><i>${esc(c.n)}</i></a>, ${cite} · ${esc(j.last || j.name)}, ${KIND[kind] || esc(kind)} · quoted in ${fmt(n)} later Supreme Court opinion${n === 1 ? '' : 's'}${chk === 'block' ? ' · <span class="dv-note" title="The scanned text of this case runs all its opinions together; the words were found in the whole case, and the author comes from the Supreme Court Database.">whole-case text</span>' : ''}${read ? ` · <a href="${esc(read)}">Read in the opinion</a>` : ''}</figcaption></figure>`;
    };
    return `<div class="panel jp-panel"><h4>Most-quoted passages</h4>
      <p class="dc-lede">The passages of ${esc(j.name)}’s opinions that later Supreme Court opinions quote most often. Each is shown in the opinion’s own words; the highlighted words are the ones later opinions quote, and the rest of the sentence is there for context.</p>
      ${P.q.map(card).join('')}
      <p class="attrib">Found from the quotations in later opinions (the site's citator: Caselaw Access Project, Harvard Law School Library, and CourtListener, Free Law Project), then located in the opinion text and credited only when the Supreme Court Database lineup names ${esc(j.last || j.name)} as that opinion's author. Later opinions sometimes alter a quotation (“[t]he”, an ellipsis); the page shows the original.</p>
    </div>`;
  }

  /* ---- 3. later treatment of their opinions for the Court */
  const ORDER = ['r', 'p', 'd', 'o', 'y'];
  function treatment(el, j, wroteMaj, caseLi) {
    const F = window.LexFlags;
    if (!el || !F || !wroteMaj.length) return;
    F.flags().then(m => {
      if (!el.isConnected) return;
      const by = {};
      for (const cid of wroteMaj) { const k = m.get(cid); if (ORDER.includes(k)) (by[k] = by[k] || []).push(cid); }
      const ks = ORDER.filter(k => by[k]);
      if (!ks.length) return;
      const total = ks.reduce((a, k) => a + by[k].length, 0);
      el.innerHTML = `<div class="panel jp-panel"><h4>How later decisions treated these opinions for the Court</h4>
        <p class="dc-lede">${fmt(total)} of the ${fmt(wroteMaj.length)} opinions for the Court that ${esc(j.name)} wrote carry a citator flag. No flag does not mean an opinion is still good law.</p>
        ${ks.map(k => `<h5 class="jp-h5">${F.badge(by[k][0])} ${esc(F.FLAG[k][0])} <small>${fmt(by[k].length)}</small></h5><ul class="mini-list">${by[k].slice(0, 8).map(c => caseLi(c)).join('')}</ul>${by[k].length > 8 ? `<details><summary class="muted-line">${fmt(by[k].length - 8)} more</summary><ul class="mini-list">${by[k].slice(8).map(c => caseLi(c)).join('')}</ul></details>` : ''}`).join('')}
        <p class="attrib">Flags from the site's citator: overruled and repudiated decisions from the Constitution Annotated's table and the Court's own opinions; limited and questioned computed from the words of later majority opinions. Each case page names the later decision.</p></div>`;
    }).catch(() => {});
  }

  window.LexJusticeProfile = { mount };
})();
