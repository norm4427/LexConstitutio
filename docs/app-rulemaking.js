/* The rulemakings behind the federal regulations. Loaded on demand by app-cfr.js and app-fedreg.js.
   Routes: #/code/cfr/<title>/<part>/rules[?s=<section>&k=final|open|withdrawn&q=<words>]  every rulemaking that touched the
             part since 1994, each from first notice to final rule; with ?s= the rules behind one section's current text
           #/code/fedreg/rin/<RIN>  one rulemaking, by its Regulation Identifier Number
           #/code/fedreg/docket/<id>  the documents filed under one agency docket
   Data: the Federal Register API, live (Office of the Federal Register; public domain; it allows cross-site reading).
   Documents are joined into a rulemaking by shared RIN or docket number, never by title. An identifier an agency reuses for
   unrelated rules (2120-AA64, every airworthiness directive) is not used to join. A section's rules are the Federal
   Register pages its own amendment note cites.
   An open card also shows its dockets on Regulations.gov (comment counts, supporting documents), as the Federal Register's API
   reports them, and how many court decisions cite each step (app-admin-search.js). Comments are linked, never copied: private
   people write them. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt } = C;
  const API = 'https://www.federalregister.gov/api/v1/documents.json?';
  const FIELDS = ['document_number', 'type', 'title', 'publication_date', 'effective_on', 'comments_close_on', 'citation', 'volume', 'start_page', 'end_page',
    'regulation_id_numbers', 'docket_ids', 'action', 'cfr_references', 'agencies'].map(f => `fields[]=${f}`).join('&');
  const MAX = 1000;            // documents in one answer from the API
  const FIRST_EDITION = '2017-01-03';   // the eCFR's version history starts here (app-cfr-history.js)
  const fd = d => esc(d ? (C.fmtDate ? C.fmtDate(d) : d) : '');
  const today = () => new Date().toISOString().slice(0, 10);
  const enc = encodeURIComponent;
  const partHref = (t, p, s) => `#/code/cfr/${t}/${enc(p)}${s ? '?s=' + enc(s) : ''}`;
  const rulesHref = (t, p, o) => {
    const q = Object.entries(o || {}).filter(([, v]) => v).map(([k, v]) => `${k}=${enc(v)}`).join('&');
    return `#/code/cfr/${t}/${enc(p)}/rules${q ? '?' + q : ''}`;
  };
  const docketHref = d => `#/code/fedreg/docket/${enc(d)}`;
  const rinHref = r => `#/code/fedreg/rin/${enc(r)}`;
  const frLink = d => `https://www.federalregister.gov/d/${enc(d)}`;

  const cache = new Map();
  function ask(query) {
    const url = `${API}per_page=${MAX}&order=newest&${FIELDS}&${query}`.replace(/\[/g, '%5B').replace(/\]/g, '%5D');
    if (!cache.has(url)) {
      const ctl = window.AbortController ? new AbortController() : null, tm = setTimeout(() => ctl && ctl.abort(), 30000);
      const p = fetch(url, ctl ? { signal: ctl.signal } : {}).then(r => { if (!r.ok) throw new Error('federalregister.gov answered ' + r.status); return r.json(); })
        .then(J => ({ n: J.count || 0, rows: J.results || [] })).finally(() => clearTimeout(tm));
      p.catch(() => cache.delete(url));
      cache.set(url, p);
    }
    return cache.get(url);
  }
  // the dockets behind some documents, by document number
  function askDockets(nums) {
    const url = `https://www.federalregister.gov/api/v1/documents/${nums.map(enc).join(',')}.json?${['document_number', 'type', 'docket_ids', 'dockets', 'regulations_dot_gov_info'].map(f => `fields%5B%5D=${f}`).join('&')}`;
    if (!cache.has(url)) {
      const p = fetch(url).then(r => { if (!r.ok) throw new Error('federalregister.gov answered ' + r.status); return r.json(); }).then(J => J.results || [J]);
      p.catch(() => cache.delete(url));
      cache.set(url, p);
    }
    return cache.get(url);
  }
  const askPart = (t, p, more) => ask(`conditions[cfr][title]=${enc(t)}&conditions[cfr][part]=${enc(p)}${more || ''}`);

  /* ------------------------------------------------------------ joining documents into rulemakings */
  // "Docket ID ED-2021-OCR-0166", "WC Docket Nos. 23-320, 17-108" -> ED-2021-OCR-0166; 23-320, 17-108
  function docketKeys(list) {
    const out = [];
    for (const raw of list || []) {
      const s = String(raw).toUpperCase();
      if (/^(REGULATION|FRL|RIN|PROJECT)\b/.test(s)) continue;
      const m = s.match(/\b(?=[A-Z0-9–-]*\d)[A-Z0-9]+(?:[–-][A-Z0-9]+)+\b/g) || [];
      m.forEach(x => { x = x.replace(/–/g, '-'); if (x.length > 4 && !/^FRL/.test(x)) out.push(x); });
    }
    return [...new Set(out)];
  }
  const rinsOf = d => (d.regulation_id_numbers || []).filter(r => /^\d{4}-[A-Z]{2}\d{2}$/.test(r));
  // identifiers used for many unrelated rules: over a dozen documents, most under numbers of their own
  function generic(docs, keysOf, otherOf) {
    const by = new Map();
    docs.forEach(d => keysOf(d).forEach(k => { if (!by.has(k)) by.set(k, []); by.get(k).push(d); }));
    const out = new Set();
    for (const [k, ds] of by) {
      if (ds.length <= 12) continue;
      const others = new Set(ds.map(d => otherOf(d)[0] || d.document_number));
      if (others.size > ds.length * 0.4) out.add(k);
    }
    return out;
  }
  function group(docs) {
    const dk = new Map(docs.map(d => [d, docketKeys(d.docket_ids)]));
    const gr = generic(docs, rinsOf, d => dk.get(d)), gd = generic(docs, d => dk.get(d), rinsOf);
    const up = new Map(docs.map(d => [d, d]));
    const find = d => { while (up.get(d) !== d) { up.set(d, up.get(up.get(d))); d = up.get(d); } return d; };
    const first = new Map();
    docs.forEach(d => [...rinsOf(d).filter(r => !gr.has(r)), ...dk.get(d).filter(r => !gd.has(r))].forEach(k => {
      if (first.has(k)) up.set(find(d), find(first.get(k))); else first.set(k, d);
    }));
    const sets = new Map();
    docs.forEach(d => { const r = find(d); if (!sets.has(r)) sets.set(r, []); sets.get(r).push(d); });
    return [...sets.values()].map(ds => {
      ds.sort((a, b) => a.publication_date.localeCompare(b.publication_date) || (a.start_page || 0) - (b.start_page || 0));
      return { docs: ds, rins: [...new Set(ds.flatMap(rinsOf))].filter(r => !gr.has(r)), ...outcome(ds) };
    }).sort((a, b) => b.last.localeCompare(a.last));
  }

  /* ------------------------------------------------------------ what each document does */
  // [key, label, legal effect]; from the document's type and the agency's own "action" line
  function step(d) {
    const a = (d.action || '').toLowerCase(), t = d.type || '', ti = (d.title || '').toLowerCase();
    const about = a || ti;
    if (t === 'Correction' || /^(correct|.*[;,:] ?(technical )?correct)/.test(a)) return ['fix', t === 'Proposed Rule' ? 'Proposal corrected' : 'Correction'];
    if (/withdraw/.test(a)) return t === 'Rule' ? ['withdrawn-rule', 'Rule withdrawn'] : ['withdrawn', 'Proposal withdrawn'];
    if (t === 'Proposed Rule') {
      if (/advance|\banprm\b|intent to (regulate|negotiate)|request for information/.test(about)) return ['advance', 'Early notice: asks for views before proposing'];
      if (/supplemental/.test(about)) return ['prop', 'Supplemental proposal: not law'];
      if (/exten(d|sion)|reopen/.test(a)) return ['comment', 'Comment period extended or reopened'];
      if (/hearing|meeting/.test(a) && !/proposed rul/.test(a)) return ['comment', 'Hearing or meeting'];
      return ['prop', 'Proposed rule: not law'];
    }
    if (t === 'Rule') {
      if (/interpret(ive|ation)|advisory opinion|policy statement|statement of policy|guidance/.test(a) && !/final rule|interim/.test(a)) return ['guide', "Agency's interpretation: not binding law by itself"];
      if (/delay|postpone|stay\b|suspen/.test(a)) return ['date', 'Effective date delayed or rule stayed'];
      if (/(announcement|confirmation|notification) of (the )?(effective|compliance|applicability)/.test(a)) return ['date', 'Effective or compliance date announced'];
      if (/interim|temporary/.test(a)) return ['final', /temporary/.test(a) ? 'Temporary rule' : 'Interim final rule'];
      if (/direct final/.test(a)) return ['final', 'Direct final rule'];
      if (/resci(nd|ssion)|removal/.test(a)) return ['final', 'Final rule: rescission'];
      return ['final', 'Final rule'];
    }
    return ['other', t === 'Notice' ? 'Notice' : 'Related document'];
  }
  function outcome(ds) {
    const st = ds.map(d => [d, step(d)]);
    const lastOf = k => st.filter(([, s]) => s[0] === k).pop();
    const fin = lastOf('final'), prop = lastOf('prop') || lastOf('advance'), wd = lastOf('withdrawn'), wr = lastOf('withdrawn-rule');
    const last = ds[ds.length - 1].publication_date;
    let state = 'other';
    if (fin && !(wr && wr[0].publication_date >= fin[0].publication_date)) state = 'final';
    else if (wd || wr) state = 'withdrawn';
    else if (prop) state = 'open';
    const lead = (fin || prop || st[st.length - 1])[0];
    return { state, last, lead, final: fin && fin[0], proposed: (st.find(([, s]) => s[0] === 'prop') || [])[0] };
  }
  const STATE = {
    final: () => '<span class="fr-chip final">Final rule issued</span>',
    withdrawn: () => '<span class="fr-chip end">Withdrawn</span>',
    // ten years without a final rule is not "pending" in any useful sense, and only the agency can say it was dropped
    open: g => `<span class="fr-chip prop">Proposed; no final rule found</span>${g.proposed && g.proposed.comments_close_on >= today() ? `<span class="fr-chip">Comments open until ${fd(g.proposed.comments_close_on)}</span>` : ''}`,
    other: () => ''
  };

  /* ------------------------------------------------------------ drawing */
  const dayBefore = d => { const x = new Date(d + 'T12:00:00Z'); x.setUTCDate(x.getUTCDate() - 1); return x.toISOString().slice(0, 10); };
  function stepLi(d, t, p, sec, hit, top) {
    const [k, label] = step(d), now = today(), same = (d.title || '') === top;   // the card's own title isn't repeated
    const eff = d.effective_on, isRule = k === 'final';
    const cmp = isRule && t && eff && eff > FIRST_EDITION && eff <= now
      ? `<a href="#/code/cfr/${t}/${enc(p)}/history?a=${dayBefore(eff)}&b=${eff}${sec ? '&s=' + enc(sec) : ''}">What the text changed</a>` : '';
    const dates = [isRule && eff ? (eff > now ? `takes effect ${fd(eff)}` : `effective ${fd(eff)}`) : '',
      k === 'prop' || k === 'advance' || k === 'comment' ? (d.comments_close_on ? `comments ${d.comments_close_on < now ? 'closed' : 'due'} ${fd(d.comments_close_on)}` : '') : ''].filter(Boolean);
    return `<li class="rm-step rm-${k}${hit ? ' rm-hit' : ''}"><div class="rm-when">${fd(d.publication_date)}</div>
      <div class="rm-what"><b>${esc(label)}</b>${same ? '' : `<a class="rm-t" href="${frLink(d.document_number)}" target="_blank" rel="noopener">${esc(d.title || 'Untitled')}</a>`}
      <div class="fr-meta">${[same ? `<a href="${frLink(d.document_number)}" target="_blank" rel="noopener">${esc(d.citation || 'Read it')} ↗</a>` : esc(d.citation || ''), ...dates, cmp].filter(Boolean).join(' · ')}<span data-cites="fr/${esc(d.document_number)}"></span></div></div></li>`;
  }
  function card(g, t, p, sec, hits, open) {
    const n = g.docs.length, agencies = [...new Set(g.docs.flatMap(d => (d.agencies || []).map(a => a.name).filter(Boolean)))];
    const span = g.proposed && g.final && g.final.publication_date > g.proposed.publication_date ? months(g.proposed.publication_date, g.final.publication_date) : '';
    const noProp = g.state === 'final' && !g.proposed;
    return `<details class="rm-card"${open ? ' open' : ''} data-docs="${esc(g.docs.slice(-60).map(d => d.document_number).join(','))}"><summary><span class="rm-title">${esc(g.lead.title || 'Untitled')}</span>
        <span class="rm-sum">${STATE[g.state](g)}<span class="fr-meta">${fmt(n)} document${n === 1 ? '' : 's'}, ${n > 1 && g.docs[0].publication_date.slice(0, 4) !== g.last.slice(0, 4) ? g.docs[0].publication_date.slice(0, 4) + ' to ' : ''}${g.last.slice(0, 4)}${span ? ` · ${span} from proposal to final rule` : ''}</span></span></summary>
      <ol class="rm-line">${g.docs.map(d => stepLi(d, t, p, sec, hits && hits.has(d.document_number), g.lead.title || '')).join('')}</ol>
      <div class="rm-dockets"></div>
      ${noProp ? '<p class="fr-meta">No proposed rule shares this rule\'s RIN or docket number. Some rules are issued without one; an older proposal may have carried a different number.</p>' : ''}
      <p class="fr-meta">${[agencies.slice(0, 3).map(esc).join('; '), ...g.rins.slice(0, 3).map(r => `<a href="${rinHref(r)}">RIN ${esc(r)}</a>`)].filter(Boolean).join(' · ')}</p></details>`;
  }
  /* the dockets of a card's documents: [{id, title, docs: [{id, type, n, open, close, url}], nsup, sup: [[id, title]]}] */
  function dockets(rows) {
    const by = new Map();
    const at = (id, title) => { if (!by.has(id)) by.set(id, { id, title: '', docs: [], nsup: 0, sup: new Map() }); const o = by.get(id); if (title && !o.title) o.title = title; return o; };
    rows.forEach(r => {
      (r.dockets || []).forEach(k => {
        const o = at(k.id, k.title);
        o.nsup = Math.max(o.nsup, k.supporting_documents_count || 0);
        (k.supporting_documents || []).forEach(s => o.sup.set(s.document_id, s.title));
        (k.documents || []).forEach(d => { if (!o.docs.some(x => x.id === d.id)) o.docs.push({ id: d.id, type: r.type, n: d.comment_count || 0, open: !!d.regulations_dot_gov_open_for_comment, close: (d.comment_end_date || '').slice(0, 10), url: d.comment_url || '' }); });
      });
      // the FCC takes comments in its own system, so a count from Regulations.gov would mislead
      const i = r.regulations_dot_gov_info || {};
      if (i.agency_id === 'FCC') docketKeys(r.docket_ids).filter(x => /^\d\d-\d{1,3}$/.test(x)).forEach(x => { at(x, '').fcc = true; });
    });
    return [...by.values()].map(o => ({ ...o, sup: [...o.sup] }));
  }
  const GOV = 'https://www.regulations.gov/', out = (u, t) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t)} ↗</a>`;
  function docketHtml(list) {
    const fcc = list.filter(k => k.fcc && !k.docs.length);
    list = list.filter(k => !fcc.includes(k));
    return (fcc.length ? `<div class="rm-dk"><b>FCC docket${fcc.length === 1 ? '' : 's'}</b> ${fcc.slice(0, 8).map(k => `<a href="${docketHref(k.id)}">${esc(k.id)}</a> (${out('https://www.fcc.gov/ecfs/search/docket-detail/' + enc(k.id), 'comments and filings')})`).join(', ')}</div>` : '') + list.slice(0, 6).map(k => {
      const line = k.docs.filter(d => d.n || d.open).map(d => `${d.n ? out(`${GOV}document/${enc(d.id)}/comment`, `${fmt(d.n)} comment${d.n === 1 ? '' : 's'}`) + ` on the ${d.type === 'Proposed Rule' ? 'proposal' : d.type === 'Rule' ? 'rule' : 'notice'}` : ''}${d.open && !(d.close && d.close < today()) && d.url ? `${d.n ? ', ' : ''}${out(d.url, 'Send a comment')}${d.close ? ` by ${fd(d.close)}` : ''}` : ''}`).filter(Boolean);
      const sup = k.nsup ? `<details class="rm-sup"><summary>${fmt(k.nsup)} supporting document${k.nsup === 1 ? '' : 's'}</summary><ul class="fr-mini">${k.sup.slice(0, 12).map(([id, t]) => `<li>${out(`${GOV}document/${enc(id)}`, t || id)}</li>`).join('')}${k.nsup > Math.min(12, k.sup.length) ? `<li>${out(`${GOV}docket/${enc(k.id)}/document`, 'The rest of the docket')}</li>` : ''}</ul></details>` : '';
      return `<div class="rm-dk"><b>Docket <a href="${docketHref(k.id)}">${esc(k.id)}</a></b>${k.title ? ` ${esc(k.title)}` : ''}
        <div class="fr-meta">${[...line, out(`${GOV}docket/${enc(k.id)}`, 'Open on Regulations.gov')].join(' · ')}</div>${sup}</div>`;
    }).join('') + (list.length > 6 ? `<p class="fr-meta">And ${fmt(list.length - 6)} more dockets.</p>` : '');
  }
  function fill(c) {
    if (!c.open || c.dataset.done) return;
    c.dataset.done = '1';
    const box = c.querySelector('.rm-dockets');
    askDockets(c.dataset.docs.split(',')).then(rows => { box.innerHTML = docketHtml(dockets(rows)); }).catch(() => { delete c.dataset.done; });
    C.citeCounts(c);
  }
  // open cards now, the others when a reader opens them
  function watch(el) {
    if (!el.dataset.watch) { el.dataset.watch = '1'; el.addEventListener('toggle', e => { if (e.target.matches('.rm-card')) fill(e.target); }, true); }
    el.querySelectorAll('.rm-card[open]').forEach(fill);
  }
  function months(a, b) {
    const m = Math.round((new Date(b) - new Date(a)) / 2629800000);
    return m < 1 ? 'under a month' : m < 24 ? `${m} month${m === 1 ? '' : 's'}` : `${Math.round(m / 12 * 10) / 10} years`;
  }
  const credit = '<p class="attrib">From the Federal Register API (Office of the Federal Register, National Archives; public domain), read when you open this page; it starts in 1994. Documents are joined when they share a Regulation Identifier Number or docket number. Comment counts and supporting documents are those Regulations.gov last reported to it; some agencies take comments on their own sites. A final rule may since have been amended, stayed or set aside by a court.</p>';
  const failed = (e, url) => `<div class="empty"><h3>Couldn't reach the Federal Register</h3><p>${esc(e.name === 'AbortError' ? 'It took too long to answer.' : e.message)} <a href="${url}" target="_blank" rel="noopener">See the documents on federalregister.gov ↗</a></p></div>`;

  /* ------------------------------------------------------------ one section's rules */
  // "[45 FR 30955, May 9, 1980, as amended at 85 FR 30572, 30579, May 19, 2020; ...]" -> [{v, p, date}]
  const MON = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, oct: 10, nov: 11, dec: 12 };
  function noteCites(note) {
    const out = [], re = /\b(\d{1,3}) FR (\d{1,6})((?:, \d{1,6}(?!\d*,? \d{4}))*),? ?(?:([A-Z][a-z]{2,8})\.? (\d{1,2}), (\d{4}))?/g;
    let m;
    while ((m = re.exec(note))) {
      const mo = m[4] && MON[m[4].slice(0, 3).toLowerCase()];
      const o = { v: +m[1], p: +m[2], date: mo ? `${m[6]}-${String(mo).padStart(2, '0')}-${m[5].padStart(2, '0')}` : '' };
      if (!out.some(x => x.v === o.v && x.p === o.p)) out.push(o);
    }
    return out;
  }
  // the section's own note, else the part's or subpart's Source note above it (which covers every section without one)
  function sectionNote(items, sec, re) {
    let at = '', src = '', wantSrc = false;
    for (const [k, v] of items) {
      if (typeof v !== 'string') continue;
      const m = k === 'h' && re.exec(v);
      if (m) { if (at === sec) break; at = m[2] || m[3]; }
      else if (k === 'h' && /^Source:?$/i.test(v.trim())) { if (at === sec) break; wantSrc = true; continue; }
      else if (at === sec && /^\[.*\bFR \d/.test(v)) return { note: v, own: true };
      else if (wantSrc && /\bFR \d/.test(v)) src = v;
      wantSrc = false;
    }
    return { note: at === sec ? src : '', own: false };
  }
  const holds = (d, c) => +d.volume === c.v && d.start_page <= c.p && c.p <= d.end_page;
  async function sectionDocs(t, p, cites, pool) {
    const out = [];
    await Promise.all(cites.map(async (c, i) => {
      let d = pool.find(x => holds(x, c));
      if (!d && c.date >= '1994-01-01') {
        const J = await askPart(t, p, `&conditions[publication_date][is]=${c.date}`);
        d = J.rows.find(x => holds(x, c));
      }
      out[i] = d || null;
    }));
    return out;
  }

  function shell(t, p, head, sub, heading) {
    app.innerHTML = `<div class="fade-in code-sec">${head(`<a href="#/code">Statutes</a><span>/</span><a href="#/code/cfr">Federal regulations</a><span>/</span><a href="#/code/cfr/${esc(t)}">Title ${esc(t)}</a><span>/</span><a href="${partHref(t, p)}">Part ${esc(p)}</a>`,
      `<span class="code-cite">${esc(heading)}</span>${sub}`, '')}
      <section class="section"><div id="rm-body"><p class="muted-line" role="status"><span class="spinner sm"></span> Asking the Federal Register…</p></div>${credit}</section></div>`;
    return document.getElementById('rm-body');
  }

  function viewPart(t, p, params, head) {
    const sec = params.get('s') || '';
    if (sec) return viewSection(t, p, sec, head);
    const el = shell(t, p, head, 'Rulemaking history', `${t} CFR Part ${p}`), here = location.hash.split('?')[0];
    const more = `https://www.federalregister.gov/documents/search?conditions%5Bcfr%5D%5Btitle%5D=${enc(t)}&conditions%5Bcfr%5D%5Bpart%5D=${enc(p)}`;
    askPart(t, p).then(J => {
      if (location.hash.split('?')[0] !== here || !el.isConnected) return;
      const gs = group(J.rows);
      if (!gs.length) { el.innerHTML = `<p class="muted-line"><a href="${partHref(t, p)}">← Text of the part</a></p><div class="empty"><h3>No rulemaking since 1994</h3><p>The Federal Register lists no rule or proposal for this part from 1994 on. The notes at the end of each section cite older rules.</p></div>`; return; }
      const st = { k: params.get('k') || '', q: params.get('q') || '' }, cut = J.n > J.rows.length;
      const num = k => gs.filter(g => g.state === k).length;
      el.innerHTML = `<p class="muted-line"><a href="${partHref(t, p)}">← Text of the part</a></p>
        <p>${cut ? `The newest ${fmt(J.rows.length)} documents, back to ${fd(J.rows[J.rows.length - 1].publication_date)}` : `${fmt(J.rows.length)} document${J.rows.length === 1 ? '' : 's'} since 1994`}, in ${fmt(gs.length)} rulemaking${gs.length === 1 ? '' : 's'}: from the first notice to the final rule. ${cut ? `<a href="${more}" target="_blank" rel="noopener">Older ones on federalregister.gov ↗</a>` : ''}</p>
        <div class="code-tools rm-tools"><div class="seg" role="group" aria-label="Show">${[['', 'All', gs.length], ['final', 'Final', num('final')], ['open', 'Proposed only', num('open')], ['withdrawn', 'Withdrawn', num('withdrawn')]].filter(x => !x[0] || x[2]).map(([k, l, n]) => `<button type="button" data-k="${k}" aria-pressed="${k === st.k}" class="${k === st.k ? 'on' : ''}">${l} ${fmt(n)}</button>`).join('')}</div>
          <input type="search" class="input" id="rm-q" placeholder="Words in a title, RIN or docket" aria-label="Filter rulemakings" value="${esc(st.q)}"></div>
        <p class="muted-line" id="rm-n" role="status"></p><div id="rm-list"></div>`;
      let shown = 20;
      const draw = () => {
        const words = st.q.toLowerCase().split(/\s+/).filter(Boolean);
        const rows = gs.filter(g => (!st.k || g.state === st.k) && words.every(w => g.docs.some(d => `${d.title} ${(d.regulation_id_numbers || []).join(' ')} ${(d.docket_ids || []).join(' ')} ${d.citation}`.toLowerCase().includes(w))));
        document.getElementById('rm-n').textContent = st.k || words.length ? `${fmt(rows.length)} of ${fmt(gs.length)} match, newest first.` : '';
        const list = document.getElementById('rm-list');
        list.innerHTML = (rows.slice(0, shown).map((g, i) => card(g, t, p, '', null, i === 0)).join('') || '<p class="muted-line">Nothing matches.</p>')
          + (rows.length > shown ? `<p><button class="btn btn-ghost" id="rm-more">Show ${fmt(Math.min(20, rows.length - shown))} more</button></p>` : '');
        watch(el);
        const b = document.getElementById('rm-more'); if (b) b.onclick = () => { shown += 20; draw(); };
      };
      const keep = () => { history.replaceState(history.state, '', rulesHref(t, p, st)); };
      el.querySelectorAll('[data-k]').forEach(b => b.addEventListener('click', () => { st.k = b.dataset.k; shown = 20; el.querySelectorAll('[data-k]').forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', x === b); }); keep(); draw(); }));
      let tm = 0;
      document.getElementById('rm-q').addEventListener('input', e => { clearTimeout(tm); tm = setTimeout(() => { st.q = e.target.value.trim(); shown = 20; keep(); draw(); }, 200); });
      draw();
    }).catch(e => { if (el.isConnected) el.innerHTML = failed(e, more); });
  }

  async function viewSection(t, p, sec, head) {
    const el = shell(t, p, head, `The rules behind § ${esc(sec)}`, `${t} CFR § ${sec}`);
    const alt = `https://www.ecfr.gov/current/title-${enc(t)}/part-${enc(p)}/section-${enc(sec)}`;
    try {
      const X = window.LexCFR, M = await X.partMeta(t, p), row = M.s.find(x => x[0] === sec);
      if (!row) { el.innerHTML = `<div class="empty"><h3>§ ${esc(sec)} isn't in this part</h3><p><a href="${rulesHref(t, p)}">Rulemaking history of Part ${esc(p)}</a></p></div>`; return; }
      // the note that covers a section may sit in an earlier page of the part (its Source note), so read up to the section's own
      let items = await X.chunk(t, p, row[2]);
      if (row[2] > 0 && !sectionNote(items, sec, X.secRe(p)).note) items = [].concat(...await Promise.all(Array.from({ length: row[2] + 1 }, (_, i) => X.chunk(t, p, i))));
      const N = sectionNote(items, sec, X.secRe(p)), cites = noteCites(N.note);
      const top = `<p class="muted-line"><a href="${partHref(t, p, sec)}">← § ${esc(sec)} ${esc(row[1])}</a> · <a href="${rulesHref(t, p)}">All rulemaking on Part ${esc(p)}</a></p>`;
      if (!cites.length) { if (el.isConnected) el.innerHTML = `${top}<div class="empty"><h3>No Federal Register citation</h3><p>The text of this section doesn't cite the rule that adopted it. The part's rulemaking history lists every rule since 1994.</p></div>`; return; }
      const J = await askPart(t, p);
      const docs = await sectionDocs(t, p, cites, J.rows);
      // rulemakings come from the part's list; when that list is cut short, from each rule's own RIN
      const pool = new Map(J.rows.map(d => [d.document_number, d]));
      docs.filter(Boolean).forEach(d => pool.set(d.document_number, d));
      if (J.n > J.rows.length) {
        const rins = [...new Set(docs.filter(Boolean).flatMap(rinsOf))].slice(0, 8);
        (await Promise.all(rins.map(r => ask(`conditions[regulation_id_number]=${enc(r)}`).catch(() => ({ rows: [] }))))).forEach(x => { if (x.n <= x.rows.length) x.rows.forEach(d => pool.set(d.document_number, d)); });
      }
      if (!el.isConnected) return;
      const gs = group([...pool.values()]), used = new Set(), hits = new Set(docs.filter(Boolean).map(d => d.document_number));
      const parts = [];
      cites.map((c, i) => [c, docs[i]]).reverse().forEach(([c, d]) => {
        if (d) { const g = gs.find(x => x.docs.includes(d)) || group([d])[0]; if (used.has(g)) return; used.add(g); parts.push(card(g, t, p, sec, hits, parts.length < 2)); }
        else parts.push(`<p class="rm-old"><a href="https://www.govinfo.gov/link/fr/${c.v}/${c.p}" target="_blank" rel="noopener">${c.v} FR ${c.p}${c.date ? `, ${fd(c.date)}` : ''} ↗</a> <span class="fr-meta">${c.date && c.date < '1994-01-01' ? 'before the online Federal Register; page image on GovInfo' : 'page image on GovInfo'}</span></p>`);
      });
      el.innerHTML = `${top}<p>${N.own ? 'The rules this section\'s own note cites as its source and amendments' : 'This section has no note of its own, so these are the rules its part or subpart names as its source'}, newest first. The marked step is the rule cited.</p>
        <p class="muted-line rm-note">${esc(N.note)}</p>${parts.join('')}`;
      watch(el);
    } catch (e) { if (el.isConnected) el.innerHTML = failed(e, alt); }
  }

  /* ------------------------------------------------------------ one rulemaking, by RIN or by docket */
  function shellId(cite, head) {
    app.innerHTML = `<div class="fade-in code-sec">${head('<a href="#/code">Statutes</a><span>/</span><a href="#/code/fedreg">Federal Register</a><span>/</span><a href="#/code/fedreg/rules">Rules</a>', `<span class="code-cite">${esc(cite)}</span><span id="rm-h">Rulemaking</span>`, '')}
      <section class="section"><div id="rm-body"><p class="muted-line" role="status"><span class="spinner sm"></span> Asking the Federal Register…</p></div>${credit}</section></div>`;
    return document.getElementById('rm-body');
  }
  // o: {query, more, reused(docs), many, none}
  function viewId(el, o) {
    ask(o.query).then(J => {
      if (!el.isConnected) return;
      const docs = J.rows.filter(d => ['Rule', 'Proposed Rule', 'Correction', 'Notice', 'Uncategorized Document'].includes(d.type) && (!o.has || o.has(d)));
      if (!docs.length) { el.innerHTML = `<div class="empty"><h3>Nothing under this number</h3><p>${o.none}</p></div>`; return; }
      const reused = o.reused(docs), gs = reused ? group(docs) : [{ docs: docs.slice().reverse(), rins: [...new Set(docs.flatMap(rinsOf))].filter(r => r !== o.rin), ...outcome(docs.slice().reverse()) }];
      const cfr = new Map();
      docs.forEach(d => (d.cfr_references || []).forEach(r => { if (r.title && r.part) cfr.set(`${r.title}/${r.part}`, [r.title, r.part]); }));
      const parts = [...cfr.values()].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
      if (!reused) document.getElementById('rm-h').textContent = gs[0].lead.title;
      const one = parts.length === 1 ? parts[0] : ['', ''], total = o.has ? docs.length : J.n, rest = J.n > J.rows.length;
      el.innerHTML = `${reused ? `<p>${o.many}: ${fmt(total)}${rest && (o.has || J.n >= 10000) ? ' or more' : ''} documents since 1994. ${total > docs.length ? `The newest ${fmt(docs.length)} are` : 'They are'} grouped by ${o.rin ? 'docket' : 'rulemaking'} below.</p>` : ''}
        ${gs.slice(0, 40).map((g, i) => card(g, String(one[0]), String(one[1]), '', null, !reused || !i)).join('')}
        ${gs.length > 40 || rest ? `<p><a href="${o.more}" target="_blank" rel="noopener">All of them on federalregister.gov ↗</a></p>` : ''}
        ${parts.length ? `<h2>Regulations it touches</h2><div class="code-regs">${parts.slice(0, 60).map(([t, p]) => `<a class="tag" href="${partHref(t, p)}">${esc(t)} CFR Part ${esc(p)}</a>`).join(' ')}</div>` : ''}`;
      watch(el);
    }).catch(e => { if (el.isConnected) el.innerHTML = failed(e, o.more); });
  }
  const search = (k, v) => `https://www.federalregister.gov/documents/search?conditions%5B${k}%5D=${enc(v)}`;
  function viewRin(rin, head) {
    rin = rin.toUpperCase();
    const el = shellId('RIN ' + rin, head);
    if (!/^\d{4}-[A-Z]{2}\d{2}$/.test(rin)) { el.innerHTML = '<div class="empty"><h3>Not a RIN</h3><p>A Regulation Identifier Number looks like 1870-AA16.</p></div>'; return; }
    viewId(el, { rin, query: `conditions[regulation_id_number]=${enc(rin)}`, more: search('regulation_id_number', rin),
      reused: docs => generic(docs, rinsOf, d => docketKeys(d.docket_ids)).has(rin), many: 'The agency uses this number for many separate rules',
      none: 'The Federal Register has no document with this RIN since 1994. An agency gets the number before it publishes anything.' });
  }
  function viewDocket(id, head) {
    id = id.trim().toUpperCase();
    const el = shellId('Docket ' + id, head);
    if (!/^[A-Z0-9][A-Z0-9_.-]{3,60}$/.test(id) || !/\d/.test(id)) { el.innerHTML = '<div class="empty"><h3>Not a docket number</h3><p>A docket number looks like EPA-HQ-OAR-2023-0234.</p></div>'; return; }
    // the API also answers with longer numbers that contain this one
    viewId(el, { query: `conditions[docket_id]=${enc(id)}`, more: search('docket_id', id), has: d => docketKeys(d.docket_ids).includes(id),
      reused: docs => generic(docs, d => docketKeys(d.docket_ids), rinsOf).has(id), many: 'The agency files many separate actions under this docket',
      none: `The Federal Register has no document filed under this docket since 1994. ${/^[A-Z]+-.*\d{4}-/.test(id) ? out(`${GOV}docket/${enc(id)}`, 'Look for it on Regulations.gov') : ''}` });
  }

  window.LexRulemaking = { part: viewPart, rin: viewRin, docket: viewDocket, rulesHref, rinHref, _test: { dockets, docketHtml, docketKeys, group, step, outcome, noteCites, sectionNote, holds, months } };
})();
