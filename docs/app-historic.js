/* Separate historical editions. Never present these OCR texts as current law. */
(() => {
  const {app, esc, loadData, loadScriptOnce} = window.LexCore;
  const base = '#/historic';
  const crumbs = '<div class="crumbs"><a href="#/library">Library</a> / <a href="#/historic">Historical state constitutions</a></div>';
  const title = x => x.name + (x.edition < 1776 ? ' charter' : '') + ' · ' + x.edition;
  const years = x => 'Approx. ' + x.from + (x.until ? '–' + x.until : ' onward, as amended');
  const warning = 'These are public-domain scans transcribed by OCR. The printing includes editorial notes, later amendments and occasional omissions. Verify wording and dates in the scan before quoting.';
  async function view(seg, params) {
    const hash = location.hash;
    try {
      const data = await loadData('historic/index', 'HISTORIC_INDEX');
      if (hash !== location.hash) return;
      const doc = data.find(x => x.id === seg[1]);
      if (seg[1] && !doc) throw Error('Unknown edition');
      if (!doc) {
        const groups = [['all','All editions'],['1791','1791'],['1868','1868'],['early','1776–1800']];
        const key = groups.find(([k]) => params.get('year') === k)?.[0] || 'all';
        const list = data.filter(x => key === 'all' || (key === 'early' ? x.edition >= 1776 && x.edition <= 1800 : x.snapshots.includes(+key)));
        list.sort((a,b) => a.name.localeCompare(b.name) || a.edition-b.edition);
        app.innerHTML = `<div class="page-head">${crumbs}<h1>Historical state constitutions</h1>
          <p>Browse Francis Newton Thorpe’s 1909 collection. Year filters identify the governing instrument around the end of each year. They do not reconstruct its exact wording on that date. Connecticut and Rhode Island retained colonial charters after independence.</p>
          ${window.LexCore.cornerTabs?.('historic') || ''}<nav class="seg" style="margin-top:16px" aria-label="Editions in force">${groups.map(([k,label]) => `<a class="${k === key ? 'on' : ''}" href="${base}?year=${k}">${label}</a>`).join('')}</nav>
          <p>${warning}</p></div><section class="section"><h2>${list.length} editions</h2>
          <div class="jgrid">${list.map(x => `<a class="jcard" href="${base}/${x.id}?year=${key}"><h3>${esc(title(x))}</h3><p>${years(x)}</p><div class="foot">Thorpe · Vol. ${x.volume} <b>Read →</b></div></a>`).join('')}</div></section>`;
        return;
      }
      await loadScriptOnce('data/historic/' + doc.id + '.js');
      if (hash !== location.hash) return;
      const rows = window.HISTORIC_TEXT[doc.id];
      const jump = rows.map((r,i) => [r,i]).filter(([r]) => /^(?:article|art\.|chapter|part)\s+.{1,18}$/i.test(r.text));
      const back = ['1791','1868','early'].includes(params.get('year')) ? '?year=' + params.get('year') : '';
      app.innerHTML = `<div class="rd-wrap"><div class="reader">${crumbs}
        <h1>${esc(title(doc))}</h1><div class="publine">${years(doc)} · <a href="${esc(doc.source)}" target="_blank" rel="noopener">Thorpe (1909), volume ${doc.volume} ↗</a></div>
        <p class="attrib">${warning} Reconstruction-era changes and provisional governments require particular care.</p>
        <a href="${base}${back}">← Back to editions</a>
        ${jump.length ? '<p><label>Jump to heading <select class="select" id="historical-jump"><option value="">Choose…</option>' + jump.map(([r,i]) => `<option value="${i}">${esc(r.text)}</option>`).join('') + '</select></label></p>' : ''}
        <div class="reader-body">${rows.map((r,i) => `<p id="historic-${i}" style="scroll-margin-top:140px;overflow-wrap:anywhere">${esc(r.text)}</p>`).join('')}</div></div></div>`;
      const focus = n => { if (/^\d+$/.test(n)) document.getElementById('historic-' + n)?.scrollIntoView(); };
      const menu = document.getElementById('historical-jump');
      if (menu) menu.onchange = () => focus(menu.value);
      if (params.has('p')) requestAnimationFrame(() => focus(params.get('p')));
    } catch {
      if (hash === location.hash) app.innerHTML = crumbs + '<p>Unable to load this historical edition. <a href="#/historic">Browse editions</a></p>';
    }
  }
  window.LexHistoric = {view};
})();
