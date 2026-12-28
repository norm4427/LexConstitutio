/* Statutes > U.S. Code > a section's "Earlier versions" tab (PLANS/duet-statute-history.md): every annual edition of the
   Code on GovInfo since the 1994 edition, folded into the distinct versions of the section, a word-by-word comparison of
   any two, the version in force on a date, and the version in force when each decision on this site that cites the
   section was decided.
   Route: #/code/<title>/<section>?tab=versions[&a=<version>&b=<version>][&on=YYYY-MM-DD] (docs/app-code.js mounts it)
   Data: usc/hist/<title>/<section>.js on the R2 mirror (scripts/build_usc_history.py), window.USC_HIST["42/1983"];
   the citing decisions come from usc/cites/ (scripts/build_usc_cites.py). */
(function () {
  const C = window.LexCore;
  const { esc, fmt, hashFor, fmtDate } = C;
  const R2 = 'https://statutes.lexconstitutio.com/usc/';
  const base = () => window.USC_HIST_BASE || R2;
  const pend = {};
  function script(url, get) {
    const v = get();
    if (v) return Promise.resolve(v);
    if (!pend[url]) pend[url] = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = url;
      s.onload = () => { const x = get(); if (x) res(x); else { delete pend[url]; rej(new Error('Empty data file')); } };
      s.onerror = () => { delete pend[url]; rej(new Error('missing')); };
      document.body.appendChild(s);
    });
    return pend[url];
  }
  // same file names as build_usc_history.file_key and build_usc_cites.cite_path
  const fileKey = k => String(k).split('/').map(x => encodeURIComponent(x.replace(/~/g, '~~').replace(/:/g, '~3A').replace(/ /g, '_'))).join('/');
  const load = (t, k) => script(`${base()}hist/${t}/${fileKey(k)}.js?v=${window.LC_VER || ''}`, () => (window.USC_HIST || {})[`${t}/${k}`]).then(unpool);
  // each different paragraph is stored once (pool) and a version lists the numbers of its paragraphs
  function unpool(H) {
    if (H.pool) { H.v.forEach(v => { v.p = v.p.map(i => H.pool[i]); }); delete H.pool; }
    return H;
  }
  const loadCites = (t, k) => script(`${base()}cites/${t}/${fileKey(k)}.js?cv=${window.USC_CV || ''}`, () => (window.USC_C || {})[`${t}/${k}`]);

  /* ------------------------------------------------------------ dates and versions */
  const ct2iso = c => c ? `${c.slice(0, 4)}-${c.slice(4, 6)}-${c.slice(6, 8)}` : '';
  const day = iso => iso ? fmtDate(iso) : '';
  const edLabel = v => v.y[0] === v.y[1] ? `${v.y[0]} edition` : `${v.y[0]}–${v.y[1]} editions`;
  const plCite = id => /^\d+-\d+$/.test(id) ? `Pub. L. ${id.replace('-', '–')}` : id.replace(/^(\d{4}-\d{2}-\d{2}) (ch\. .+)$/, (m, d, c) => `Act of ${fmtDate(d)}, ${c}`);
  const lawHref = (t, k, id) => hashFor(`code/${t}/${k}`, { tab: 'leghist', law: id });

  /* The version in force on a date: the newest edition current through that date or earlier. An edition prints the law
     as of its "current through" date, so laws approved after that date and on or before the asked-for date are named
     as possible later changes. Before the first edition, the first edition is shown with the laws after the date. */
  function versionAt(H, iso) {
    const vs = H.v || [];
    if (!vs.length || !iso) return null;
    let at = -1;
    vs.forEach((v, i) => { if (ct2iso(v.ct[0]) <= iso) at = i; });
    const before = at < 0;
    const i = before ? 0 : at;
    const v = vs[i];
    let ct = v.ct[0];
    if (!before) (H.ed || []).forEach(([, c]) => { if (c >= v.ct[0] && c <= v.ct[1] && ct2iso(c) <= iso) ct = c; });
    const all = H.laws || [];
    let laws;
    if (before) {          // laws the first edition's credit names that came after the date
      const named = creditIds(v.src);
      laws = all.filter(L => L[1] && L[1] > iso && (!v.src || named.has(L[0])));
    } else if (vs[i + 1]) {   // the laws that made the next version, approved by the date
      laws = changedBy(H, i + 1).filter(L => L[1] && L[1] <= iso);
    } else laws = all.filter(L => L[1] && L[1] > ct2iso(ct) && L[1] <= iso);
    const last = vs[vs.length - 1];
    const after = !before && i === vs.length - 1 && iso > ct2iso(last.ct[1]);
    return { i, v, before, ct, laws, after };
  }

  // the law ids a source credit names, as build_usc_history.laws_from_credit keys them
  const MON = { Jan: 1, Feb: 2, Mar: 3, Apr: 4, May: 5, June: 6, July: 7, Aug: 8, Sept: 9, Sep: 9, Oct: 10, Nov: 11, Dec: 12 };
  function creditIds(src) {
    const out = new Set();
    String(src || '').replace(/^\(|\)\.?$/g, '').split(/;\s*/).forEach(part => {
      const pl = /Pub\. L\. (\d{2,3})[–-](\d{1,4})/.exec(part);
      if (pl) { out.add(`${pl[1]}-${pl[2]}`); return; }
      const d = /(Jan|Feb|Mar|Apr|May|June|July|Aug|Sept?|Oct|Nov|Dec)\.? (\d{1,2}), (\d{4})/.exec(part), ch = /ch\. (\d+[A-Z]?)/.exec(part);
      if (d && ch) out.add(`${d[3]}-${String(MON[d[1]]).padStart(2, '0')}-${d[2].padStart(2, '0')} ch. ${ch[1]}`);
    });
    return out;
  }
  // the laws behind the change from version i-1 to version i: those its source credit adds; without credits (a repeal,
  // an omission), the laws dated between the two
  function changedBy(H, i) {
    const vs = H.v, a = vs[i - 1], b = vs[i], laws = H.laws || [];
    if (!a) return laws.filter(L => L[1] && L[1] <= ct2iso(b.ct[0])).slice(-1);
    if (a.src && b.src) {
      const was = creditIds(a.src), now = creditIds(b.src);
      return laws.filter(L => now.has(L[0]) && !was.has(L[0]));
    }
    return laws.filter(L => L[1] && L[1] > ct2iso(a.ct[0]) && L[1] <= ct2iso(b.ct[0]));
  }

  /* ------------------------------------------------------------ word diff (Myers, O((N+M)D)) */
  function tokens(v) {
    const out = [];
    (v.p || []).forEach((p, i) => { if (i) out.push('\n'); out.push(...p[1].split(/(\s+)/).filter(Boolean)); });
    return out;
  }
  // straight and curly quotes and the kinds of dash are the same mark: editions print them differently
  const plain = s => s.replace(/[“”]/g, '"').replace(/[‘’]/g, "'").replace(/[–—−]/g, '-');
  function diff(a, b) {
    const pa = a.map(plain), pb = b.map(plain);
    const N = a.length, M = b.length, MAX = N + M;
    const off = MAX + 1, V = new Int32Array(2 * MAX + 3), trace = [];
    let found = false;
    for (let d = 0; d <= MAX && !found; d++) {
      if (d > 3000) return null;      // too different to show word by word
      trace.push(V.slice(off - d - 1, off + d + 2));      // the only part step d reads
      for (let k = -d; k <= d; k += 2) {
        let x = k === -d || (k !== d && V[off + k - 1] < V[off + k + 1]) ? V[off + k + 1] : V[off + k - 1] + 1;
        let y = x - k;
        while (x < N && y < M && pa[x] === pb[y]) { x++; y++; }
        V[off + k] = x;
        if (x >= N && y >= M) { found = true; break; }
      }
    }
    const ops = [];
    let x = N, y = M;
    for (let d = trace.length - 1; d >= 0; d--) {
      const Vd = trace[d], at = i => Vd[i + d + 1], k = x - y;
      const pk = k === -d || (k !== d && at(k - 1) < at(k + 1)) ? k + 1 : k - 1;
      const px = at(pk), py = px - pk;
      while (x > px && y > py && x > 0 && y > 0) { ops.push(['=', b[y - 1]]); x--; y--; }
      if (d > 0) { if (x === px) { ops.push(['+', b[y - 1]]); y--; } else { ops.push(['-', a[x - 1]]); x--; } }
    }
    return ops.reverse();
  }
  // paragraphs first, then the words inside each group of changed paragraphs; long unchanged runs are folded away
  function diffHtml(A, B) {
    const ops = diff((A.p || []).map(p => p[1]), (B.p || []).map(p => p[1]));
    if (!ops) return null;
    const KEEP = 2;
    let html = '', nIns = 0, nDel = 0, ia = 0, ib = 0, same = [], dels = [], adds = [];
    const words = ps => ps.reduce((n, p) => n + p[1].split(/\s+/).filter(Boolean).length, 0);
    const mark = (ps, tag) => paras({ p: ps }, tag);
    const flushSame = end => {
      const head = html ? KEEP : 0, tail = end ? 0 : KEEP;
      if (same.length > head + tail + 3) {
        const mid = same.slice(head, same.length - tail);
        html += `${paras({ p: same.slice(0, head) })}<details class="ush-same"><summary>${fmt(mid.length)} unchanged paragraphs</summary>${paras({ p: mid })}</details>${tail ? paras({ p: same.slice(-tail) }) : ''}`;
      } else html += paras({ p: same });
      same = [];
    };
    const flushChange = () => {
      if (!dels.length && !adds.length) return;
      const w = dels.length && adds.length ? diff(tokens({ p: dels }), tokens({ p: adds })) : null;
      const kept = w ? w.filter(o => o[0] === '=' && /\S/.test(o[1])).length : 0;
      if (w && kept >= 0.3 * Math.min(words(dels), words(adds))) {
        const r = wordHtml(w, adds); html += r.html; nIns += r.nIns; nDel += r.nDel;
      } else { html += mark(dels, 'del') + mark(adds, 'ins'); nDel += words(dels); nIns += words(adds); }
      dels = []; adds = [];
    };
    for (const [op] of ops) {
      if (op === '=') { flushChange(); same.push(B.p[ib]); ia++; ib++; }
      else { if (same.length) flushSame(false); if (op === '-') dels.push(A.p[ia++]); else adds.push(B.p[ib++]); }
    }
    flushChange();
    if (same.length) flushSame(true);
    return { html, nIns, nDel };
  }
  // ps: the new paragraphs, for their indents
  function wordHtml(ops, ps) {
    let n = 0;
    const open = () => { const st = (ps[n++] || ['0'])[0]; return `<p class="usc-b ${st === 'h' ? 'ush-h' : st === 't' ? 'ush-row' : 'd' + Math.min(6, +st + 1)}">`; };
    let html = open(), cur = '', buf = '', nIns = 0, nDel = 0;
    const flush = () => { if (!buf) return; html += cur === '+' ? `<ins>${esc(buf)}</ins>` : cur === '-' ? `<del>${esc(buf)}</del>` : esc(buf); buf = ''; };
    for (const [op, w] of ops) {
      if (w === '\n') {
        if (op === '-') { flush(); cur = '-'; buf = ' ¶ '; flush(); continue; }
        flush(); html += '</p>' + open(); cur = ''; continue;
      }
      if (op !== cur) { flush(); cur = op; }
      if (op === '+' && /\S/.test(w)) nIns++;
      if (op === '-' && /\S/.test(w)) nDel++;
      buf += w;
    }
    flush();
    return { html: html + '</p>', nIns, nDel };
  }

  /* ------------------------------------------------------------ rendering */
  // a version's paragraphs; 'h' is a heading, 't' a table row, a digit the indent; tag marks them all struck or added
  const paras = (v, tag) => (v.p || []).map(p => {
    const x = tag ? `<${tag}>${esc(p[1])}</${tag}>` : esc(p[1]);
    return p[0] === 'h' ? `<p class="usc-b ush-h"><b>${x}</b></p>` : p[0] === 't' ? `<p class="usc-b ush-row">${x}</p>` : `<p class="usc-b d${Math.min(6, +p[0] + 1)}">${x}</p>`;
  }).join('');
  const lawList = (t, k, laws) => laws.map(L => `<a href="${lawHref(t, k, L[0])}">${esc(plCite(L[0]))}</a>${L[1] ? ` <span class="m">(${esc(day(L[1]))})</span>` : ''}`).join(', ');

  function mount(pane, t, k, params, o) {
    o = o || {};
    const cite = o.cite || `${t} U.S.C. § ${k}`;
    pane.innerHTML = '<p class="muted-line">Loading earlier versions…</p>';
    load(t, k).then(H => render(pane, t, k, params, H, cite)).catch(() => {
      pane.innerHTML = `<h2>Earlier versions</h2><p class="muted-line">No earlier editions of ${esc(cite)} are on file yet. The current text and its full amendment history are on the History &amp; notes tab.</p>`;
    });
  }

  function render(pane, t, k, params, H, cite) {
    const vs = H.v || [], n = vs.length;
    const H_ = o => hashFor(`code/${t}/${k}`, Object.assign({ tab: 'versions', a: params.get('a') || undefined, b: params.get('b') || undefined, on: params.get('on') || undefined }, o));
    const ia = Math.min(n - 1, Math.max(0, params.has('a') ? +params.get('a') : Math.max(0, n - 2)));
    const ib = Math.min(n - 1, Math.max(0, params.has('b') ? +params.get('b') : n - 1));
    const on = /^\d{4}-\d{2}-\d{2}$/.test(params.get('on') || '') ? params.get('on') : '';
    const eds = H.ed || [], first = eds[0], last = eds[eds.length - 1];
    const opt = sel => vs.map((v, i) => `<option value="${i}"${i === sel ? ' selected' : ''}>${esc(edLabel(v))}${v.st ? ` (${esc(v.st)})` : ''}</option>`).join('');
    const rows = vs.map((v, i) => {
      const ch = changedBy(H, i);
      return `<tr${on && versionAt(H, on) && versionAt(H, on).i === i ? ' class="on"' : ''}><td><b>${esc(edLabel(v))}</b>${v.k ? `<br><span class="m">printed as ${esc(v.k)}${v.ku && v.ku < v.y[1] ? ` through the ${v.ku} edition` : ''}</span>` : ''}${v.st ? ` <span class="tag">${esc(v.st)}</span>` : ''}</td>
        <td>${esc(day(ct2iso(v.ct[0])))}${v.ct[1] !== v.ct[0] ? ` to ${esc(day(ct2iso(v.ct[1])))}` : ''}</td>
        <td>${i === 0 ? (ch.length ? `Text as of the earliest edition; last changed by ${lawList(t, k, ch)}` : 'Text as of the earliest edition') : ch.length ? lawList(t, k, ch) : '<span class="m">No new law in the source credit: an editorial change, or an earlier law taking effect</span>'}</td>
        <td class="ush-act">${i > 0 ? `<a href="${H_({ a: i - 1, b: i })}">Compare with earlier</a>` : ''}</td></tr>`;
    }).join('');
    const at = on ? versionAt(H, on) : null;
    const atHtml = at ? `<div class="ush-at" role="status"><p><b>${esc(day(on))}:</b> ${at.before ? `before the earliest edition on GovInfo (${esc(edLabel(at.v))}, current through ${esc(day(ct2iso(at.v.ct[0])))}).` : `${at.v.st ? `listed as ${esc(at.v.st)} in the` : 'the text printed in the'} ${esc(edLabel(at.v))}; the edition for this date is current through ${esc(day(ct2iso(at.ct)))}.`}</p>
      ${at.laws.length ? `<p>${at.before ? 'That text already includes changes made after this date by ' : 'Changed after that edition and by this date: '}${lawList(t, k, at.laws)}. ${at.before ? 'The earlier wording is in those laws and in the Amendments notes on the History &amp; notes tab.' : 'A change can take effect later than the day the law was approved; its effective-date note says when.'}</p>` : ''}
      ${at.after ? `<p>Laws after ${esc(day(ct2iso(at.v.ct[1])))} are not in these editions; the current text on the Text tab is newer.</p>` : ''}
      <a class="link-arrow" href="${H_({ a: at.i, b: n - 1, on: undefined })}#ush-cmp">Compare with the latest edition →</a> &nbsp; <a class="link-arrow" href="${hashFor('asof', { c: cite, on })}">Decisions as of this date →</a></div>` : '';
    const A = vs[ia], B = vs[ib];
    const d = ia !== ib ? diffHtml(A, B) : null;
    pane.innerHTML = `<h2>Earlier versions <small>${fmt(n)} version${n === 1 ? '' : 's'} in ${fmt(eds.length)} edition${eds.length === 1 ? '' : 's'}</small></h2>
      <p class="muted-line">The text of ${esc(cite)} in every annual edition of the United States Code on GovInfo${first ? `, ${first[0]} to ${last[0]}` : ''}. Editions with the same text are folded into one version. Each edition prints the law as it stood on the date it is current through.${H.from ? ` Earlier editions printed it as ${esc(H.from.replace('/', ' U.S.C. § '))}.` : ''}</p>
      <form class="ush-on" data-on><label for="ush-date">Version in force on</label> <input id="ush-date" class="input" type="date" name="on" value="${esc(on)}" min="1900-01-01" max="2100-12-31"> <button class="btn btn-ghost" type="submit">Show</button>${on ? ` <a class="linkish" href="${H_({ on: undefined })}">Clear</a>` : ''}</form>
      ${atHtml}
      <div class="usc-table-wrap"><table class="usc-hist ush-tl"><thead><tr><th>Version</th><th>Current through</th><th>Changed by</th><th aria-label="Compare"></th></tr></thead><tbody>${rows}</tbody></table></div>
      <h2 id="ush-cmp">Compare two versions</h2>
      ${n < 2 ? '<p class="muted-line">The text is the same in every edition on file.</p>' : `<form class="ush-cmp" data-cmp><label>From <select class="input" name="a">${opt(ia)}</select></label> <label>to <select class="input" name="b">${opt(ib)}</select></label> <button class="btn btn-ghost" type="submit">Compare</button></form>
      ${ia === ib ? `<p class="muted-line">Pick two different versions.</p>${paras(A)}` : d ? `<p class="muted-line ush-key"><del>Struck</del> ${fmt(d.nDel)} word${d.nDel === 1 ? '' : 's'} · <ins>Added</ins> ${fmt(d.nIns)} word${d.nIns === 1 ? '' : 's'}${ib > ia && changedBy(H, ib).length ? ` · by ${lawList(t, k, vs.slice(ia + 1, ib + 1).flatMap((_, j) => changedBy(H, ia + 1 + j)))}` : ''}</p><div class="usc-text ush-diff">${d.html}</div>` : `<p class="muted-line">These versions differ too much to compare word by word; here they are side by side.</p><div class="ush-two"><div><h3>${esc(edLabel(A))}</h3>${paras(A)}</div><div><h3>${esc(edLabel(B))}</h3>${paras(B)}</div></div>`}
      ${B.src ? `<p class="usc-src"><b>Source credit in the ${esc(edLabel(B))}:</b> ${esc(B.src)}</p>` : ''}`}
      <h2>Decisions citing this section, with the version then in force</h2><div id="ush-cases"><p class="muted-line">Loading decisions…</p></div>
      <p class="attrib">Annual editions of the United States Code prepared by the Office of the Law Revision Counsel and published on GovInfo (U.S. Government Publishing Office). Public domain. An edition is a compilation; where a title is not enacted as positive law, the Statutes at Large are the legal evidence of the text.</p>`;
    const fo = pane.querySelector('[data-on]');
    fo.addEventListener('submit', e => { e.preventDefault(); location.hash = H_({ on: fo.on.value || undefined }); });
    const fc = pane.querySelector('[data-cmp]');
    if (fc) fc.addEventListener('submit', e => { e.preventDefault(); location.hash = H_({ a: fc.a.value, b: fc.b.value }); });
    if (params.has('a') && !params.get('on')) requestAnimationFrame(() => { const el = pane.querySelector('#ush-cmp'); if (el) el.scrollIntoView({ block: 'start' }); });
    casesPane(pane.querySelector('#ush-cases'), t, k, H, H_);
  }

  const COURTS = { sc: 'Supreme Court', ca1: '1st Cir.', ca2: '2d Cir.', ca3: '3d Cir.', ca4: '4th Cir.', ca5: '5th Cir.', ca6: '6th Cir.', ca7: '7th Cir.',
    ca8: '8th Cir.', ca9: '9th Cir.', ca10: '10th Cir.', ca11: '11th Cir.', cadc: 'D.C. Cir.', cafc: 'Fed. Cir.' };
  const caseHref = r => r[0] === 'sc' ? `#/case/${r[1]}` : `#/circuit/${r[0]}/${(r[2] || '').slice(0, 4)}/${r[1]}`;   // as in app-code.js

  // the most-discussed decisions since the first edition, Supreme Court first, each with the version in force that day
  function casesPane(el, t, k, H, H_) {
    if (!el) return;
    loadCites(t, k).then(D => {
      const first = +ct2iso((H.v[0] || { ct: [''] }).ct[0]).slice(0, 4);
      const rows = (D.rows || []).filter(r => r[2] && +r[2].slice(0, 4) >= first - 1);
      rows.sort((a, b) => (a[0] !== 'sc') - (b[0] !== 'sc') || b[5] - a[5] || b[2].localeCompare(a[2]));
      const top = rows.slice(0, 25);
      if (!top.length) { el.innerHTML = '<p class="muted-line">No decision on this site cites the section after the first edition on file.</p>'; return; }
      const multi = H.v.length > 1;
      el.innerHTML = `<p class="muted-line">${multi ? 'The edition current on the day each decision came down. A change approved shortly before a decision may not have applied to the facts the court reviewed.' : 'The text was the same in every edition on file, so each of these decisions read the version shown above.'} ${fmt(rows.length)} decision${rows.length === 1 ? '' : 's'} since ${esc(String(first))}${rows.length > top.length ? `; the ${top.length} that discuss it most` : ''}.</p>
        <ul class="usc-cites ush-cases">${top.map(r => { const at = versionAt(H, r[2]); return `<li><div><a href="${caseHref(r)}"><b>${esc(r[3] || 'Untitled')}</b></a> <span class="m">${esc(COURTS[r[0]] || r[0])} · ${esc(fmtDate(r[2]))}</span>
          <div class="m2">${at ? `${at.before ? 'Before the first edition on file' : `In force: <a href="${H_({ on: r[2] })}">the text of the ${esc(edLabel(at.v))}</a>`}${at.laws.length ? ` · later change: ${at.laws.map(L => esc(plCite(L[0]))).join(', ')}` : ''}` : ''}</div></div></li>`; }).join('')}</ul>`;
    }).catch(() => { el.innerHTML = '<p class="muted-line">No decision on this site cites this section.</p>'; });
  }

  window.LexUSCHistory = { mount, versionAt, load, loadCites, paras, edLabel, plCite, ct2iso, _test: { diff, diffHtml, unpool, tokens, changedBy, creditIds, ct2iso, fileKey } };
})();
