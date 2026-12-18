/* Title and part views for the GovInfo eCFR snapshot built by build_cfr.py. */
(function () {
  const { app, esc } = window.LexCore;
  const root = '#/code/cfr';
  const external = (t, p) => `<a href="https://www.ecfr.gov/current/title-${t}${p ? '/part-' + p : ''}" target="_blank" rel="noopener">Read ${p ? 'part ' + p : 'title ' + t} on eCFR ↗</a>`;
  // The Pages tree contains only outlines. Load a single compressed, pinned part on demand.
  async function fetchPart(t, part, digest) {
    const url = 'https://raw.githubusercontent.com/norm4427/LexConstitutio/4421a9c1c9f5ac4d1d9b60fd775eea9e5c33ede3/' + t + '/' + part + '.json.gz';
    const response = await fetch(url, {credentials: 'omit'});
    if (!response.ok) throw Error('Part unavailable');
    const bytes = await response.arrayBuffer();
    const sum = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
    if (Array.from(sum, b => b.toString(16).padStart(2, '0')).join('') !== digest) throw Error('Invalid part');
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
    return new Response(stream).json();
  }

  function render(rows) {
    let table = false, html = '';
    const end = '</tbody></table></div>';
    for (const [kind, value] of rows) {
      if (kind === 'row') {
        if (!table) html += '<div class="usc-table-wrap"><table class="usc-statute-table"><tbody>';
        table = true;
        html += '<tr>' + value.map(c => `<td>${esc(c)}</td>`).join('') + '</tr>';
      } else {
        if (table) html += end;
        table = false;
        html += kind === 'h' ? `<h2>${esc(value)}</h2>` : `<p class="usc-b">${esc(value)}</p>`;
      }
    }
    return html + (table ? end : '');
  }

  window.LexCFR = async function (seg, names, head, local) {
    const hash = location.hash;
    const t = seg[2], p = seg[3];
    const crumbs = `<a href="#/code">Statutes</a><span>/</span><a href="${root}">Federal regulations</a>`;
    if (!/^(?:[1-9]|[1-4]\d|50)$/.test(t)) {
      app.innerHTML = head(crumbs, 'Code of Federal Regulations', 'Text from the <a href="https://www.govinfo.gov/bulkdata/ECFR">GovInfo eCFR collection</a>, downloaded December 18, 2026. Title 35 is reserved. Check the current eCFR for changes.') +
        '<section class="section"><div class="code-titles">' + names.slice(1).map((name, i) =>
          `<a class="code-title" href="${root}/${i + 1}"><b>${i + 1}</b><span>${esc(name)}</span></a>`).join('') + '</div></section>';
      return;
    }
    const part = /^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(p || '') ? p : '';
    const trail = crumbs + `<span>/</span><a href="${root}/${t}">Title ${t}</a>`;
    const title = `Title ${t} · ${esc(names[t])}`;
    app.innerHTML = head(crumbs, title, t === '35' ? 'Reserved.' : 'Loading regulations…');
    if (t === '35') return;
    try {
      const index = await local('cfr/t' + t, () => window.CFR_INDEX?.[t]);
      if (location.hash !== hash) return;
      const extra = part.startsWith('note-');
      const note = `<a href="https://www.govinfo.gov/bulkdata/ECFR/title-${t}/ECFR-title${t}.xml">GovInfo XML</a> · Retrieved Dec 18, 2026 · ${external(t, extra ? '' : part)}`;
      if (!part) {
        app.innerHTML = head(crumbs, title, note) + '<section class="section"><div class="code-titles">' +
          index.parts.map(([n, label]) => `<a class="code-title" href="${root}/${t}/${n}"><b class="code-num-long">${esc(n)}</b><span>${esc(label)}</span></a>`).join('') + '</div></section>';
        return;
      }
      const i = index.parts.findIndex(([n]) => n === part);
      if (i < 0) throw new Error('Missing part');
      const body = index.sha256 ? await fetchPart(t, part, index.sha256[part]) :
        await local(`cfr/${t}/p${part}`, () => window.CFR_BODY?.[t + '/' + part]);
      if (location.hash !== hash) return;
      // A single tax part spans multiple volumes. Bound DOM size without splitting a table.
      const starts = [0];
      for (let j = 1500; j < body.length; j += 1500) {
        while (j < body.length && body[j][0] === 'row') j++;
        if (j < body.length) starts.push(j);
      }
      const page = Math.min(starts.length, Math.max(1, parseInt(new URLSearchParams(hash.split('?')[1]).get('page'), 10) || 1));
      const jump = starts.length > 1 ? '<label>Reading segment <select class="select" id="cfr-segment">' +
        starts.map((start, j) => {
          const first = body.slice(start, starts[j + 1]).find(r => r[0] === 'h');
          return `<option value="${j+1}"${j+1 === page ? ' selected' : ''}>${j+1} of ${starts.length} · ${esc((first?.[1] || '').slice(0, 52))}</option>`;
        }).join('') + '</select></label> <small>Find searches this segment.</small>' : '';
      const nav = j => index.parts[j] ? `<a class="btn btn-ghost" href="${root}/${t}/${index.parts[j][0]}">${j < i ? '← ' : ''}Part ${index.parts[j][0]}${j > i ? ' →' : ''}</a>` : '<span></span>';
      app.innerHTML = `<div class="article code-sec"><div><div class="crumbs">${trail}</div>
        <h1><span class="code-cite">${t} CFR${extra ? '' : ' Part ' + part}</span> ${esc(index.parts[i][1])}</h1>
        <div class="publine">${note}</div><p class="attrib">Text edition. Check the current eCFR for amendments, formatting, figures and formulas.</p>
        ${jump}<div id="code-pane"><div class="usc-text">${render(body.slice(starts[page-1], starts[page]))}</div></div>
        <div class="code-pn">${page > 1 ? `<a class="btn btn-ghost" href="${root}/${t}/${part}?page=${page-1}">← Previous segment</a>` : nav(i - 1)}${page < starts.length ? `<a class="btn btn-ghost" href="${root}/${t}/${part}?page=${page+1}">Next segment →</a>` : nav(i + 1)}</div></div></div>`;
      if (jump) app.querySelector('#cfr-segment').onchange = e => { location.hash = root + '/' + t + '/' + part + '?page=' + e.target.value; };
    } catch {
      if (location.hash === hash) app.innerHTML = head(trail, title, `This edition is unavailable here. ${external(t, part)}`);
    }
  };
})();
