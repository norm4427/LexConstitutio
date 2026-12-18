/* Title and part views for the GovInfo eCFR snapshot built by build_cfr.py. */
(function () {
  const { app, esc } = window.LexCore;
  const root = '#/code/cfr';
  const external = (t, p) => `<a href="https://www.ecfr.gov/current/title-${t}${p ? '/part-' + p : ''}" target="_blank" rel="noopener">Read ${p ? 'part ' + p : 'title ' + t} on eCFR ↗</a>`;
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
      app.innerHTML = head(crumbs, 'Code of Federal Regulations', 'Browse by title. Where a copy is unavailable, follow the link to the current Electronic Code of Federal Regulations.') +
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
      const note = `GovInfo eCFR${index.date ? ' · ' + esc(index.date) : ' · Edition date unavailable'}. ${external(t, part)}`;
      if (!part) {
        app.innerHTML = head(crumbs, title, note) + '<section class="section"><div class="code-titles">' +
          index.parts.map(([n, label]) => `<a class="code-title" href="${root}/${t}/${n}"><b class="code-num-long">${esc(n)}</b><span>${esc(label)}</span></a>`).join('') + '</div></section>';
        return;
      }
      const i = index.parts.findIndex(([n]) => n === part);
      if (i < 0) throw new Error('Missing part');
      const body = await local(`cfr/${t}/p${part}`, () => window.CFR_BODY?.[t + '/' + part]);
      if (location.hash !== hash) return;
      const nav = j => index.parts[j] ? `<a class="btn btn-ghost" href="${root}/${t}/${index.parts[j][0]}">${j < i ? '← ' : ''}Part ${index.parts[j][0]}${j > i ? ' →' : ''}</a>` : '<span></span>';
      app.innerHTML = `<div class="article code-sec"><div><div class="crumbs">${trail}</div>
        <h1><span class="code-cite">${t} CFR Part ${part}</span>${esc(index.parts[i][1])}</h1>
        <div class="publine">${note}</div><p class="attrib">Text edition. Check the current eCFR for amendments, formatting, figures and formulas.</p>
        <div id="code-pane"><div class="usc-text">${render(body)}</div></div>
        <div class="code-pn">${nav(i - 1)}${nav(i + 1)}</div></div></div>`;
    } catch {
      if (location.hash === hash) app.innerHTML = head(trail, title, `This edition is unavailable here. ${external(t, part)}`);
    }
  };
})();
