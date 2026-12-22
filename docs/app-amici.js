/* Amicus filer pages (#/amici directory and #/amicus/<slug> detail page).
   Loaded on first use by app.js. Data: docs/data/amici-index.js and sharded docs/data/amici/<xx>.js
   built by scripts/build_amicus_filers.py from docs/data/parties/*.js (Supreme Court dockets, OT2004 on). */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt, loadData, loadScriptOnce } = C;

  const SUP_LABEL = { p: 'Petitioner', r: 'Respondent', n: 'Neither party' };
  const US_STATES = new Set([
    'alabama', 'alaska', 'arizona', 'arkansas', 'california', 'colorado', 'connecticut',
    'delaware', 'florida', 'georgia', 'hawaii', 'idaho', 'illinois', 'indiana', 'iowa',
    'kansas', 'kentucky', 'louisiana', 'maine', 'maryland', 'massachusetts', 'michigan',
    'minnesota', 'mississippi', 'missouri', 'montana', 'nebraska', 'nevada', 'new hampshire',
    'new jersey', 'new mexico', 'new york', 'north carolina', 'north dakota', 'ohio',
    'oklahoma', 'oregon', 'pennsylvania', 'rhode island', 'south carolina', 'south dakota',
    'tennessee', 'texas', 'utah', 'vermont', 'virginia', 'washington', 'west virginia',
    'wisconsin', 'wyoming'
  ]);
  const ALIASES = {
    'aclu': 'american-civil-liberties-union',
    'chamber-of-commerce-of-the-united-states': 'chamber-of-commerce-of-the-united-states-of-america',
    'u-s-chamber-of-commerce': 'chamber-of-commerce-of-the-united-states-of-america',
    'united-states-chamber-of-commerce': 'chamber-of-commerce-of-the-united-states-of-america',
    'united-states-of-america': 'united-states',
    'cato-institue': 'cato-institute',
    'afl-cio': 'american-federation-of-labor-and-congress-of-industrial-organizations',
    'aba': 'american-bar-association',
    'nacdl': 'national-association-of-criminal-defense-lawyers'
  };

  function slugify(name) {
    return String(name || '').toLowerCase()
      .normalize('NFD').replace(/[\u0300-\u036f]/g, '')
      .replace(/&/g, ' and ')
      .replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
  }

  function slugFromParty(raw) {
    let s = String(raw || '').replace(/\s+/g, ' ').trim();
    if (!s) return '';
    s = s.replace(/,?\s+(?:in\s+support\s+of|supporting)\s+.+$/i, '').trim();
    s = s.replace(/(?:,?\s+et\s+al\.?|\s+and\s+others)+\s*[.,;]*$/i, '').replace(/^The\s+/i, '').replace(/^[ ,;]+|[ ,;]+$/g, '');
    if (s.endsWith('.') && !/\b(Inc|Corp|Co|Ltd|No|St|Jr|Sr|Dr|Prof|U\.S|D\.C)\.$/i.test(s)) s = s.slice(0, -1).trim();
    const m = /^(States?|Commonwealths?)\s+of\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b(.*)$/.exec(s);
    if (m && US_STATES.has(m[2].toLowerCase())) {
      const kind = m[1].toLowerCase(), st = m[2], rest = m[3] || '';
      if (kind.startsWith('states') || /other state/i.test(rest) || (rest.match(/,/g) || []).length >= 2 || /\band\s+[A-Z]/.test(rest)) {
        return slugify(st + '-state-coalition');
      }
      if (!rest.replace(/[ ,;.]/g, '')) return slugify('state-of-' + st);
    }
    if (US_STATES.has(s.toLowerCase())) return slugify('state-of-' + s);
    const key = s.replace(/,?\s+(?:Inc\.?|LLC|LLP|Corp\.?|Corporation|Co\.?|Ltd\.?)\s*$/i, '')
      .replace(/,?\s+et\s+al\.?$/i, '').replace(/[ ,;.]+$/g, '');
    const sl = slugify(key);
    return ALIASES[sl] || sl;
  }

  function loadIndex() {
    return loadData('amici-index', 'AMICI_INDEX');
  }

  function loadShard(sh) {
    if (window.AMICI_S && window.AMICI_S[sh]) return Promise.resolve(window.AMICI_S[sh]);
    return loadScriptOnce('data/amici/' + sh + '.js').then(() => (window.AMICI_S || {})[sh] || {});
  }

  function tile(num, label, sub) {
    return `<div class="em-tile"><b>${num}</b><span>${esc(label)}</span>${sub ? `<small>${esc(sub)}</small>` : ''}</div>`;
  }

  function viewIndex(params) {
    app.innerHTML = `<div class="prose"><h1>Amicus curiae filers</h1><div class="loading" role="status"><span class="spinner"></span> Loading amicus filer index…</div></div>`;
    loadIndex().then(ix => {
      if (!ix || !ix.list) throw new Error('Amicus index unavailable.');
      const all = ix.list;
      const totalBriefs = all.reduce((a, r) => a + r[2], 0);
      const q0 = (params && params.get && params.get('q')) || '';
      const sort0 = (params && params.get && params.get('sort')) || 'count';
      const maxRows = 250;

      app.innerHTML = `<div class="prose">
        <h1>Amicus curiae filers</h1>
        <p class="lead">Organizations, state coalitions, and government offices listed as amicus curiae on two or more Supreme Court dockets since October Term 2004.</p>${C.scotusTabs ? C.scotusTabs('amici') : ''}
        <div class="em-tiles" style="margin:1rem 0 1.2rem">
          ${tile(fmt(all.length), 'organizations indexed', '2+ Supreme Court cases')}
          ${tile(fmt(totalBriefs), 'amicus appearances', 'deduplicated per case')}
          ${tile('OT2004–2026', 'docket coverage', 'from supremecourt.gov dockets')}
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:.6rem;align-items:center;margin:.8rem 0 1rem">
          <input id="am-q" class="input" type="search" value="${esc(q0)}" placeholder="Filter organizations (e.g. Cato, ACLU, Texas)…" aria-label="Filter amicus organizations" style="flex:1;min-width:220px;max-width:420px">
          <select id="am-sort" class="input" aria-label="Sort organizations" style="width:auto">
            <option value="count"${sort0 === 'count' ? ' selected' : ''}>Most frequent</option>
            <option value="name"${sort0 === 'name' ? ' selected' : ''}>Name (A–Z)</option>
            <option value="recent"${sort0 === 'recent' ? ' selected' : ''}>Most recent</option>
          </select>
          <span id="am-count" style="font-size:.86rem;color:var(--ink-3)"></span>
        </div>
        <div id="am-list"></div>
        <p class="attrib" style="margin-top:1.2rem">Built from <code>docs/data/parties</code> (Supreme Court docket sheets on supremecourt.gov). Names are normalized to merge “The …”, trailing “et al.”, corporate suffixes, common acronyms, and multi-state coalitions led by a named state. Organizations appearing in only one docket are omitted to keep the index compact.</p>
      </div>`;

      const qEl = document.getElementById('am-q');
      const sEl = document.getElementById('am-sort');
      const cEl = document.getElementById('am-count');
      const lEl = document.getElementById('am-list');

      const draw = () => {
        const q = (qEl.value || '').trim().toLowerCase();
        const sort = sEl.value;
        let rows = q ? all.filter(r => r[1].toLowerCase().includes(q) || r[0].includes(q)) : all.slice();
        if (sort === 'name') rows.sort((a, b) => a[1].localeCompare(b[1]));
        else if (sort === 'recent') rows.sort((a, b) => (b[4] - a[4]) || (b[2] - a[2]) || a[1].localeCompare(b[1]));
        else rows.sort((a, b) => (b[2] - a[2]) || a[1].localeCompare(b[1]));
        const shown = rows.slice(0, maxRows);
        cEl.textContent = rows.length === shown.length
          ? `${fmt(rows.length)} organization${rows.length === 1 ? '' : 's'}`
          : `Showing top ${fmt(shown.length)} of ${fmt(rows.length)}`;
        if (!shown.length) {
          lEl.innerHTML = `<div class="empty"><h3>No matching organizations</h3><p>Try a shorter name or clear the filter.</p></div>`;
          return;
        }
        lEl.innerHTML = `<div class="st-scroll"><table class="st-table st-num">
          <thead><tr><th style="text-align:left">Organization</th><th>Cases</th><th>Years</th></tr></thead>
          <tbody>${shown.map(r => `<tr>
            <td style="text-align:left"><a href="#/amicus/${encodeURIComponent(r[0])}">${esc(r[1])}</a></td>
            <td>${fmt(r[2])}</td>
            <td style="white-space:nowrap">${r[3] && r[4] ? (r[3] === r[4] ? esc(String(r[3])) : `${esc(String(r[3]))}–${esc(String(r[4]))}`) : '—'}</td>
          </tr>`).join('')}</tbody>
        </table></div>`;
      };
      let tm;
      qEl.addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(draw, 120); });
      sEl.addEventListener('change', draw);
      draw();
    }).catch(e => {
      app.innerHTML = `<div class="prose"><h1>Amicus curiae filers</h1><div class="empty"><h3>Could not load amicus index</h3><p>${esc(e.message)}</p></div></div>`;
    });
  }

  function viewDetail(slug) {
    const clean = decodeURIComponent(slug || '').trim().toLowerCase();
    app.innerHTML = `<div class="prose"><p><a href="#/amici">← All amicus filers</a></p><div class="loading" role="status"><span class="spinner"></span> Loading amicus profile…</div></div>`;
    loadIndex().then(ix => {
      if (!ix || !ix.list) throw new Error('Amicus index unavailable.');
      const target = ALIASES[clean] || clean;
      const meta = ix.list.find(r => r[0] === target);
      if (!meta) {
        app.innerHTML = `<div class="prose">
          <p><a href="#/amici">← All amicus filers</a></p>
          <div class="empty">
            <h3>Amicus filer not indexed</h3>
            <p>Only organizations appearing on two or more Supreme Court dockets (since OT2004) have a profile page. Search the full directory to check for alternate names.</p>
            <p><a class="btn btn-ghost btn-sm" href="#/amici?q=${encodeURIComponent(target.replace(/-/g, ' '))}">Search amicus filers</a></p>
          </div>
        </div>`;
        return;
      }
      return loadShard(meta[5]).then(sh => {
        const rec = sh[target];
        if (!rec) throw new Error('Filer record not found in shard.');
        const rows = rec.cases || [];
        const supCounts = { p: 0, r: 0, n: 0 };
        rows.forEach(r => { if (r[6] && supCounts[r[6]] !== undefined) supCounts[r[6]]++; });
        const hasSup = supCounts.p + supCounts.r + supCounts.n > 0;
        const withVote = rows.filter(r => r[4]).length;
        const unan = rows.filter(r => /^\d+–0$/.test(r[4] || '')).length;
        const yrSpan = rec.y0 && rec.y1 ? (rec.y0 === rec.y1 ? String(rec.y0) : `${rec.y0}–${rec.y1}`) : '—';
        const hasAnySupCol = hasSup;

        const counselCounts = new Map();
        rows.forEach(r => {
          const nm = (r[5] || '').trim();
          if (nm) counselCounts.set(nm, (counselCounts.get(nm) || 0) + 1);
        });
        const topCounsel = [...counselCounts.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 8);

        app.innerHTML = `<div class="prose">
          <p style="margin-bottom:.4rem"><a href="#/amici">← All amicus filers</a></p>
          <h1>${esc(rec.name)}</h1>
          <p class="lead">Amicus curiae appearances recorded on Supreme Court dockets (OT2004–2026).</p>
          <div class="em-tiles" style="margin:1rem 0 1.2rem">
            ${tile(fmt(rec.n), rec.n === 1 ? 'case' : 'cases', 'deduplicated per docket')}
            ${tile(yrSpan, 'years active', 'decision or term year')}
            ${tile(fmt(withVote), 'cases with vote split', unan ? `${fmt(unan)} unanimous` : '')}
            ${hasSup ? tile(fmt(supCounts.p + supCounts.r + supCounts.n), 'side stated on docket', `Pet. ${supCounts.p} · Res. ${supCounts.r} · Neither ${supCounts.n}`) : ''}
          </div>
          ${topCounsel.length ? `<section style="margin:1rem 0 1.2rem">
            <h2 style="margin-bottom:.5rem">Frequent counsel</h2>
            <div style="display:flex;flex-wrap:wrap;gap:.4rem">${topCounsel.map(([nm, cnt]) => `<span class="chip" style="white-space:normal;max-width:100%">${esc(nm)}${cnt > 1 ? ` · ${cnt}` : ''}</span>`).join('')}</div>
          </section>` : ''}
          <h2 style="margin-bottom:.5rem">Cases (${fmt(rows.length)})</h2>
          <div class="st-scroll"><table class="st-table st-num">
            <thead><tr>
              <th style="text-align:left">Case</th>
              <th>Year</th>
              ${hasAnySupCol ? '<th style="text-align:left">Side stated</th>' : ''}
              <th>Vote</th>
              <th style="text-align:left">Counsel</th>
            </tr></thead>
            <tbody>${rows.map(r => {
              const [cid, cname, cit, yr, vote, counsel, sup] = r;
              return `<tr>
                <td style="text-align:left;min-width:180px"><a href="#/case/${esc(cid)}"><i>${esc(cname)}</i></a>${cit ? `<div style="font-size:.82rem;color:var(--ink-3)">${esc(cit)}</div>` : ''}</td>
                <td style="white-space:nowrap">${esc(yr || '—')}</td>
                ${hasAnySupCol ? `<td style="text-align:left;white-space:nowrap">${esc(SUP_LABEL[sup] || '—')}</td>` : ''}
                <td style="white-space:nowrap">${esc(vote || '—')}</td>
                <td style="text-align:left">${esc(counsel || '—')}</td>
              </tr>`;
            }).join('')}</tbody>
          </table></div>
          <p style="display:block;color:var(--ink-3);font-size:.84rem;margin-top:1rem">
            <strong>About side &amp; outcome:</strong> Source dockets in <code>docs/data/parties</code> record each amicus party name and counsel of record since OT2004, but usually omit whether the brief supported petitioner or respondent (except where the docket line states “in support of …”). The winning-party field (SCDB <code>partyWinning</code>) is not published in <code>docs/data</code>, so each row shows the Court’s recorded vote split without inferring which side won.
          </p>
        </div>`;
      });
    }).catch(e => {
      app.innerHTML = `<div class="prose"><p><a href="#/amici">← All amicus filers</a></p><div class="empty"><h3>Could not load amicus profile</h3><p>${esc(e.message)}</p></div></div>`;
    });
  }

  window.LexAmici = {
    view(seg, params) {
      if (seg[0] === 'amicus' && seg[1]) viewDetail(seg[1]);
      else viewIndex(params);
    },
    slugFromParty
  };
})();
