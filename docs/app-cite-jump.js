/* A legal citation typed in the site search ("art. I, § 8, cl. 3", "Fed. R. Civ. P. 12(b)(6)", "rule 403", "21 CFR 1308.11", "Cal. Penal Code 187",
   "Federalist 78"): the card that opens the results with the provision's own words (window.LexCiteJump).
   app-search.js loads it when a search has the look of one (looks() there). Citations are read by the article writer's parser
   (app-writer-sources.js), which uses the Code pages' (app-code.js). Test: tests/cite-jump.cjs */
(function () {
  'use strict';
  const NUM = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10 };
  const RULES = ['Fed. R. Civ. P.', 'Fed. R. Crim. P.', 'Fed. R. Evid.', 'Fed. R. App. P.'];
  /* The ways to read what was typed: a list of citations the parser knows. A bare "rule 12" can be in any of the federal sets.
     {fed: 78} is a Federalist essay. */
  function readings(q) {
    q = String(q || '').replace(/[\u2010-\u2015\u2212]/g, '-').replace(/\s+/g, ' ').replace(/[\s.,;?]+$/, '').trim()
      .replace(/^(?:what (?:does|do|is|are)|explain|define|(?:the )?text of)\s+(?:the (?=u\.?s|fed|\w+ amend))?/i, '').replace(/\s+(?:says?|means?|requires?|do|provides?|prohibits?|protects?|covers?|about)$/i, '');
    let m = /^(?:the )?fed(?:eralist|\.)(?: papers?)?,? ?(?:no\.?|number|#)? ?(\d{1,2})$/i.exec(q);
    if (m) return +m[1] >= 1 && +m[1] <= 85 ? [{ fed: +m[1] }] : [];
    m = /^title (\d{1,2}),? (?:(?:of the )?(?:u\.? ?s\.? ?c\.?|u(?:nited states|\.s\.) code),? )?(?:§+|sec(?:tion|\.)?) ?(\d+[a-z]{0,3}(?:-\d+[a-z]*)*)((?: ?\(\w{1,6}\))*)$/i.exec(q);
    if (m) return [`${m[1]} U.S.C. § ${m[2]}${m[3]}`];
    m = /^(?:the )?(?:federal )?rules? (\d{1,4}(?:\.\d+)?)((?: ?\(\w{1,4}\))*)$/i.exec(q);
    if (m) return RULES.map(r => `${r} ${m[1]}${m[2].replace(/ /g, '')}`);
    // "Rule 10b-5": the Securities Exchange Act rules, 17 C.F.R. part 240
    m = /^(?:the )?(?:sec )?rule (\d{1,2}[a-g]\d?-\d{1,2})((?: ?\(\w{1,4}\))*)$/i.exec(q);
    if (m) return [`17 C.F.R. § 240.${m[1].toLowerCase()}${m[2].replace(/ /g, '')}`];
    m = /^(?:md\.?|maryland),? (?!code|const|rule)([a-z&.,' -]+?),? (?:§ ?)?(\d{1,2}[a-z]?-\d[\w.-]*(?: ?\(\w{1,5}\))*)$/i.exec(q);
    if (m) return [`Md. Code Ann., ${m[1]} § ${m[2]}`];
    // "article one section eight", "amendment fourteen"
    const w = q.replace(/\b(art(?:icle|\.)?|sec(?:tion|\.)?|cl(?:ause|\.)?|amend(?:ment|\.)?) (one|two|three|four|five|six|seven|eight|nine|ten)\b/gi, (_, a, n) => `${a} ${NUM[n.toLowerCase()]}`);
    // "section 5 of the fourteenth amendment", "clause 3 of article I section 8"
    m = /^(?:sec(?:tion|\.)?|§) ?(\d{1,2}),? of (?:the )?(.+ amendment|art(?:icle|\.)? ?[ivx\d]+)$/i.exec(w);
    if (m) return [`${m[2]}, § ${m[1]}`];
    // initials: "ORC 2903.01", "MGL c. 265 s. 1"
    const ini = w.replace(/^o\.? ?r\.? ?c\.? ?(?:§ ?)?(?=\d)/i, 'Ohio Rev. Code § ').replace(/^m\.? ?g\.? ?l\.? ?(?:a\.? ?)?c(?:h(?:apter)?)?\.? ?(\w+),? ?(?:§|s(?:ec(?:tion)?)?\.?) ?/i, 'Mass. Gen. Laws ch. $1, § ');
    if (ini !== w) return [ini];
    // "cal penal code 187": the sign some codes' citations need
    const sign = /§|sec/i.test(w) ? '' : w.replace(/^(.*[a-z]\.?),? (\d[\w.:-]*(?: ?\(\w{1,5}\))*)$/i, '$1 § $2');
    return sign && sign !== w ? [w, sign] : [w];
  }

  const words = s => String(s || '').replace(/\s+/g, ' ').trim();
  const clip = (s, n) => s.length <= n ? s : s.slice(0, n).replace(/\s+\S*$/, '') + ' …';
  // the paragraphs a citation points to: those of its subsection, or the opening ones
  function passage(r, max = 420) {
    const t = r.text || [], P = r.pins || [];
    let L = r.pin ? t.filter((_, i) => P[i] && P[i].startsWith(r.pin)) : t;
    if (!L.length) L = t;
    const out = L.map(words).join(' ');
    return (/^[a-z]/.test(out) ? '… ' : '') + clip(out, max);
  }
  const hasPin = r => !r.pin || !r.pins || r.pins.some(p => p && p.startsWith(r.pin)) || r.pins.every(p => !p);

  /* find(q) -> null when nothing typed names a provision on the site, else {h2, href, kicker, text, meta, note, more: [{t, m, href}]} */
  async function find(q) {
    const R = readings(q);
    if (!R.length) return null;
    if (R[0].fed) return { kicker: 'Founding-era source', h2: `The Federalist No. ${R[0].fed}`, href: `#/library/federalist/${R[0].fed}`, text: '', meta: '' };
    const C = window.LexCore;
    await C.loadScriptOnce('app-const-search.js').catch(() => null);
    await C.loadScriptOnce('app-writer-sources.js');
    const S = window.LexWriterSources;
    await S.ready();
    const found = (await Promise.all(R.map(async c => {
      if (!S.typed(c)) return null;
      const r = (await S.find(c))[0];
      return r && r.x && (r.meta || r.text) ? r : null;
    }))).filter(Boolean);
    const L = (found.some(hasPin) ? found.filter(hasPin) : found).filter((r, i, a) => a.findIndex(o => o.x.id === r.x.id) === i);
    if (!L.length) return null;
    const name = r => S.title(r.x) + (r.pin || ''), href = r => S.href(r.x) + (r.x.k === 's' && r.pin && /^\(/.test(r.pin) ? '/' + r.pin.slice(1, -1).split(')(').join('/') : '');
    const r = L[0], x = r.x;
    return { kicker: x.k === 'u' ? (x.st ? 'State constitution' : 'Constitution') : x.k === 'r' ? 'Regulation' : x.rl ? 'Court rule' : x.st ? 'State statute' : 'Federal statute',
      h2: name(r), href: href(r), text: passage(r), meta: r.meta || '', note: r.note || '', more: L.slice(1).map(o => ({ t: name(o), m: o.meta || '', href: href(o) })) };
  }
  function card(c) {
    const esc = window.LexCore.esc;
    return `<section class="sx-best sx-start sx-law" aria-label="The provision you cited"><div class="sx-bt"><div class="sx-bk">${esc(c.kicker)}</div>
      <h2><a href="${esc(c.href)}">${esc(c.h2)}</a></h2>${c.meta ? `<p class="sx-bm">${esc(c.meta)}</p>` : ''}
      ${c.text ? `<blockquote class="sx-lawq">${esc(c.text)}</blockquote>` : ''}${c.note ? `<p class="sx-bm"><b>${esc(c.note)}</b></p>` : ''}
      <div class="sx-rel"><a class="btn btn-primary btn-sm" href="${esc(c.href)}">Read it →</a>${(c.more || []).map(o => `<a class="chip" href="${esc(o.href)}" title="${esc(o.m)}">${esc(o.t)}</a>`).join('')}${c.rel || ''}</div></div></section>`;
  }
  window.LexCiteJump = { find, card, readings, passage };
})();
