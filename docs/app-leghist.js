/* Statutes > U.S. Code > a section's "Legislative history" tab (PLANS/duet-statute-history.md): every public law (and
   older chapter law) that enacted or amended the section, newest first, with what it changed here, the bill, its sponsor
   and steps, committee reports, Congressional Record dates, the CRS summary and the Statutes at Large page, all from
   GovInfo.
   Route: #/code/<title>/<section>?tab=leghist[&law=<id>] (docs/app-code.js mounts it)
   Data on the R2 mirror: usc/hist/<title>/<section>.js (the laws named in the section's source credits, and the
   Amendments notes, from scripts/build_usc_history.py) and usc/leg/<law>.js (scripts/build_leg_history.py). */
(function () {
  const C = window.LexCore;
  const { esc, fmt, hashFor, fmtDate } = C;
  const R2 = 'https://statutes.lexconstitutio.com/usc/';
  const base = () => window.USC_HIST_BASE || R2;
  const GI = 'https://www.govinfo.gov/';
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
  const fileKey = k => String(k).split('/').map(x => encodeURIComponent(x.replace(/~/g, '~~').replace(/:/g, '~3A').replace(/ /g, '_'))).join('/');
  // build_leg_history.law_file: '104-186', '1929-06-18 ch. 28' -> '1929-06-18_ch_28', 'R.S. §1979' -> 'RS__1979'
  const lawFile = id => id.replace(/ /g, '_').replace(/§/g, '_').replace(/[^\w-]+/g, '').replace(/^_+|_+$/g, '');
  const loadSec = (t, k) => script(`${base()}hist/${t}/${fileKey(k)}.js?v=${window.LC_VER || ''}`, () => (window.USC_HIST || {})[`${t}/${k}`]);
  const loadLaw = id => script(`${base()}leg/${encodeURIComponent(lawFile(id))}.js?v=${window.LC_VER || ''}`, () => (window.USC_LEG || {})[id]).catch(() => null);

  const plCite = id => /^\d+-\d+$/.test(id) ? `Pub. L. ${id.replace('-', '–')}` : id.replace(/^(\d{4}-\d{2}-\d{2}) (ch\. .+)$/, (m, d, c) => `Act of ${fmtDate(d)}, ${c}`);
  const ext = (href, label) => `<a href="${esc(href)}" target="_blank" rel="noopener">${esc(label)} ↗</a>`;
  const statHref = s => { const m = /^(\d+) Stat\. (\d+)/.exec(s || ''); return m ? `${GI}link/statute/${m[1]}/${m[2]}` : ''; };
  const secHref = sid => { const [t, ...k] = sid.split('/'); return `#/code/${t}/${k.join('/')}`; };
  const secCite = sid => { const [t, ...k] = sid.split('/'); return `${t} U.S.C. § ${k.join('/')}`; };
  const BILL = { hr: 'bills', s: 'bills', hjres: 'bills', sjres: 'bills', hconres: 'bills', sconres: 'bills', hres: 'bills', sres: 'bills' };

  // Resolve only exact law IDs in the same index used by the case and article pages.
  // A title within an omnibus law must not supply the name of the entire law.
  function actLinks(index) {
    const links = new Map();
    for (const [name, key, part] of index?.n || []) {
      const pl = /^pl-(\d+-\d+)$/.exec(key), ch = /^(\d{4}-\d\d-\d\d)-ch(\d+[a-z]?)$/.exec(key);
      const id = pl ? pl[1] : ch ? `${ch[1]} ch. ${ch[2]}` : '';
      if (!id || (part && links.has(id))) continue;
      links.set(id, `<a href="#/act/${encodeURIComponent(key)}">${part ? 'Act of Congress' : esc(name)} on Lex Constitutio</a>`);
    }
    return links;
  }

  function links(id, L, D, acts) {
    const m = /^(\d+)-(\d+)$/.exec(id), out = [];
    if (acts.has(id)) out.push(acts.get(id));
    if (m && +m[1] >= 104) out.push(ext(`${GI}link/plaw/${m[1]}/public/${m[2]}?link-type=html`, 'Public law text'));
    const st = (D && D.stat && D.stat[0]) || L[2];
    if (D && D.pdf) out.push(ext(D.pdf, `${st || 'Statutes at Large'} (PDF)`));
    else if (statHref(st)) out.push(ext(statHref(st), `${st} (PDF)`));
    const b = D && D.bill;
    if (b && b.c >= 103 && BILL[b.type]) out.push(ext(`${GI}link/bills/${b.c}/${b.type}/${b.n}?link-type=html`, `Bill text, ${b.cite.replace(/, \d+\w\w Cong\.$/, '')}`));
    return out;
  }

  function billLine(b) {
    const s = b.cite + (b.sponsor ? `, sponsored by ${b.sponsor}` : '') + (b.intro ? `, introduced ${fmtDate(b.intro)}` : '') + (b.cosp ? ` (${fmt(b.cosp)} cosponsor${b.cosp === 1 ? '' : 's'})` : '');
    return /\.$/.test(s) ? s : s + '.';
  }
  function lawBody(t, k, H, L, D, acts) {
    const id = L[0], am = (H.am || {})[id] || [];
    const b = D && D.bill;
    const crRow = c => { const y = +c[0].slice(0, 4); return `<li><b>${esc(fmtDate(c[0]))}</b> ${esc(c[1])}${y >= 1994 ? ` ${ext(`${GI}app/details/CREC-${c[0]}`, 'Record')}` : ''}</li>`; };
    const repRow = r => `<li>${r[1] >= 104 ? ext(`${GI}app/details/CRPT-${r[1]}${r[2] === 'H' ? 'h' : 's'}rpt${r[3]}`, r[0]) : esc(r[0])}</li>`;
    const others = ((D && D.secs) || []).filter(s => s !== `${t}/${k}`), nOthers = D && D.nsecs ? D.nsecs - 1 : others.length;
    return `${am.length ? `<h4>What it changed in this section</h4>${am.map(n => `<blockquote class="lh-am">${esc(n)}</blockquote>`).join('')}` : L[3] ? `<p class="m2">Source credit: ${esc(L[3])}${/^\d+-\d+$/.test(id) ? ` of ${esc(plCite(id))}` : ''}</p>` : ''}
      ${D && D.title ? `<p class="lh-title">${esc(D.title)}</p>` : ''}
      <p class="lh-links">${links(id, L, D, acts).join(' · ') || '<span class="m">No GovInfo link available here.</span>'}</p>
      ${b ? `<h4>Bill</h4><p>${esc(billLine(b))}</p>` : ''}
      ${(b && b.committees && b.committees.length) || (D && D.committees && D.committees.length) ? `<p class="m2">Committees: ${esc(((b && b.committees && b.committees.length) ? b.committees : D.committees).join('; '))}</p>` : ''}
      ${D && D.reports && D.reports.length ? `<h4>Committee reports</h4><ul class="lh-list">${D.reports.map(repRow).join('')}</ul>` : ''}
      ${D && D.cr && D.cr.length ? `<h4>Congressional Record</h4><ul class="lh-list">${D.cr.map(crRow).join('')}</ul>` : D && D.lh ? `<h4>Legislative history, as printed with the law</h4><p class="lh-printed">${esc(D.lh)}</p>` : ''}
      ${b && b.actions && b.actions.length ? `<details class="lh-more"><summary>Major actions <small>${fmt(b.actions.length)}</small></summary><ul class="lh-list">${b.actions.map(a => `<li><b>${esc(fmtDate(a[0]))}</b> ${esc(a[1])}</li>`).join('')}</ul></details>` : ''}
      ${b && b.summary ? `<details class="lh-more"><summary>Summary by the Congressional Research Service</summary><p>${esc(b.summary)}</p></details>` : ''}
      ${others.length ? `<p class="m2">Also changed ${nOthers > 12 ? `${fmt(nOthers)} other sections, including ` : ''}${others.slice(0, 12).map(s => `<a href="${secHref(s)}?tab=leghist&law=${encodeURIComponent(id)}">${esc(secCite(s))}</a>`).join(', ')}.</p>` : ''}`;
  }

  function mount(pane, t, k, params, o) {
    o = o || {};
    const cite = o.cite || `${t} U.S.C. § ${k}`;
    pane.innerHTML = '<p class="muted-line">Loading legislative history…</p>';
    loadSec(t, k).then(H => {
      const laws = (H.laws || []).slice().reverse();
      const index = laws.length && !window.LEX_ACTS_OFF && C.loadData
        ? C.loadData('act-names', 'ACT_NAMES').catch(() => null) : null;
      return Promise.all([Promise.all(laws.map(L => loadLaw(L[0]))), index])
        .then(([Ds, names]) => render(pane, t, k, params, H, laws, Ds, cite, actLinks(names)));
    }).catch(() => {
      pane.innerHTML = `<h2>Legislative history</h2><p class="muted-line">Could not load the legislative history for ${esc(cite)}. Check the source credit on the History &amp; notes tab.</p>`;
    });
  }

  function render(pane, t, k, params, H, laws, Ds, cite, acts) {
    const open = params.get('law') || '';
    const nRec = Ds.filter(Boolean).length;
    pane.innerHTML = `<h2>Legislative history <small>${fmt(laws.length)} law${laws.length === 1 ? '' : 's'}</small></h2>
      <p class="muted-line">Laws named in the source credits for ${esc(cite)}, newest first, with the bill, committee reports and Congressional Record dates GovInfo publishes for each. Bill details start with the 108th Congress (2003), committee reports and the Record with the 104th (1995).</p>
      ${laws.length ? laws.map((L, i) => { const D = Ds[i], short = D && (D.short || [])[0]; return `<details class="usc-note lh-law" id="law-${esc(L[0].replace(/\W+/g, '-'))}"${open === L[0] || (!open && i === 0) ? ' open' : ''}><summary><span class="lh-pl">${esc(plCite(L[0]))}</span>${L[1] ? ` <span class="m">${esc(fmtDate(L[1]))}</span>` : ''}${short ? ` <span class="lh-short">${esc(short)}</span>` : ''}${L[2] ? ` <span class="m">${esc(L[2])}</span>` : ''}${(H.am || {})[L[0]]?.length ? ' <span class="tag">amended</span>' : ''}</summary><div>${lawBody(t, k, H, L, D, acts)}</div></details>`; }).join('') : '<p class="muted-line">The source credit names no law.</p>'}
      <p class="attrib">Public laws, Statutes at Large, bill status and bill text, committee reports and the Congressional Record: GovInfo (U.S. Government Publishing Office); bill summaries by the Congressional Research Service. Public domain.${acts.size ? ' Act links use Lex Constitutio’s index of names from the Code and common usage.' : ''}${nRec < laws.length ? ` ${fmt(laws.length - nRec)} of these laws have no GovInfo record available here.` : ''}</p>`;
    if (open) requestAnimationFrame(() => { const el = pane.querySelector(`#law-${CSS.escape(open.replace(/\W+/g, '-'))}`); if (el) el.scrollIntoView({ block: 'start' }); });
  }

  window.LexLegHist = { mount, _test: { lawFile, plCite, statHref } };
})();
