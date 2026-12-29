/* Research tools (loaded with the page, small): paste-a-brief checker (#/check), Data & feeds page (#/data), My list folders and
   exports (CSV, RIS, CSL-JSON), the research trail (#/saved?tab=trail) and related articles. Everything runs in the browser; nothing is
   uploaded. app.js calls LexResearch from its router, My list and article views. */
(function () {
  'use strict';
  const $ = id => document.getElementById(id);
  const app = () => $('app');
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n).toLocaleString('en-US');
  const toast = m => { const t = $('toast'); if (!t) return; t.textContent = m; t.classList.add('show'); clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.remove('show'), 1800); };
  // first view: copy
  const store = {
    get(k, d) { try { const v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  };
  // first view: end
  const download = (name, text, type) => {
    const u = URL.createObjectURL(new Blob([text], { type })), l = document.createElement('a');
    l.href = u; l.download = name; document.body.appendChild(l); l.click(); l.remove(); setTimeout(() => URL.revokeObjectURL(u), 1000);
  };

  /* ---------------------------------------------------------------- lazy data */
  const pending = {};
  function loadScript(src) {
    if (!pending[src]) pending[src] = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = src.includes('?') ? src + '&v=' + (window.LC_VER || '') : window.lcUrl(src);
      s.onload = () => res(); s.onerror = () => { delete pending[src]; rej(new Error("Couldn't load " + src)); };
      document.body.appendChild(s);
    });
    return pending[src];
  }
  const loadGlobal = (file, g) => window[g] ? Promise.resolve(window[g]) : loadScript('data/' + file + '.js').then(() => window[g]);
  const citatorLoaded = () => window.CITATOR || null;

  /* ---------------------------------------------------------------- case matching */
  let CI = null;
  function caseIndex(ix) {
    if (CI) return CI;
    const byId = new Map(), byCite = new Map(), shared = new Map(), vol = new Map(), key = new Map();
    const sig = w => w.replace(/[^a-z0-9]/g, '');
    const STOP = new Set(['the', 'of', 'in', 're', 'ex', 'rel', 'a', 'an', 'and', 'et', 'al']);
    const first = party => { for (const w of party.toLowerCase().replace(/’/g, "'").split(/\s+/)) { const s = sig(w.replace(/'s$/, '')); if (s && !STOP.has(s)) return s; } return ''; };
    for (const e of ix.n) {
      const [id, name] = e;
      byId.set(id, e);
      for (const cit of e[8] ? [] : [e[2], e[7] === e[2] ? null : e[7]]) if (cit) {   // 142 S. Ct. 2228 and 597 U.S. 215; e[8]: its citation alone means another case on the page
        // Companion dockets can share a reporter page. Keep these starts
        // as boundaries, but never let the last row decide a bare citation.
        const code = cit.replace(/\s+/g, ' '), previous = byCite.get(code);
        if (shared.has(code)) shared.get(code).push(e);
        else if (previous) { shared.set(code, [previous, e]); byCite.delete(code); }
        else byCite.set(code, e);
        const m = /^(\d+) U\.S\. (\d+)$/.exec(cit);
        if (m) { const v = +m[1]; if (!vol.has(v)) vol.set(v, []); vol.get(v).push([+m[2], e]); }
      }
      const parts = name.split(/\s+v\.\s+/);
      if (parts.length >= 2) {
        const k = first(parts[0]) + '|' + first(parts[1]);
        if (k.length > 2) { if (!key.has(k)) key.set(k, []); key.get(k).push(e); }
      }
    }
    for (const l of vol.values()) l.sort((a, b) => a[0] - b[0]);
    CI = { byId, byCite, shared, vol, key, first };
    return CI;
  }

  const SIGNALS = /^(?:(?:See|Cf|Compare|But|Accord|Contra|E\.g|Also|And|In|Under|Per|Citing|Quoting|Following|With|Of|See also|But see|But cf|See generally|See, e\.g|Id|Ibid|The|Thus|Because|Since|Although|While|Whether|Held|Holding|Overruling|Overruled|Applying)[.,]?\s+)+/;
  const WORD = String.raw`[A-Z][A-Za-z0-9'’.&\-]*`;
  const CONN = String.raw`(?:of|the|and|for|&|ex|rel\.|de|del|la|on|in|to|at)`;
  const NAME_RX = new RegExp(String.raw`((?:In re |Ex parte )?${WORD}(?:\s+(?:${WORD}|${CONN}))*?)\s+v\.\s+(${WORD}(?:\s+(?:${WORD}|${CONN})){0,7}?)(?=,|\s*\(|;|\.\s|\s*$|\s+(?:at|and then)\b)`, 'g');
  const CITE_RX = /\b(\d{1,3})\s+U\.\s?S\.?(?:\s*\(\d+\s+[A-Z][a-z]+\.?\))?\s+(\d{1,4})\b/g;
  const SCT_RX = /\b(\d{1,3})\s+S\.\s?Ct\.\s+(\d{1,4})\b/g;
  const PIN_RX = /\b(\d{1,3})\s+U\.\s?S\.?,?\s+at\s+(\d{1,4})\b/g;
  const OTHER_RX = /\b\d{1,3}\s+(?:L\.\s?Ed\.(?:\s?2d)?|F\.(?:\s?(?:2d|3d|4th|Supp\.(?:\s?[23]d)?))?|F\.\s?App'x|A\.(?:2d|3d)?|N\.E\.(?:2d|3d)?|N\.W\.(?:2d)?|P\.(?:2d|3d)?|S\.E\.(?:2d)?|S\.W\.(?:2d|3d)?|So\.\s?(?:2d|3d)?|Cal\.\s?(?:Rptr\.|App\.)?[^\s,]*|Wall\.|Cranch|How\.|Pet\.|Wheat\.|Dall\.)\s+\d{1,4}\b/g;

  // Well-known short names, matched strictly: [short, full-name prefix, decision year, optional context the text must also contain]
  const NICK = [['Roe', 'Roe v. Wade', 1973], ['Casey', 'Planned Parenthood of Southeastern', 1992, /abortion|Planned Parenthood|undue burden|\bRoe\b/], ['Lochner', 'Lochner v. New York', 1905],
    ['Plessy', 'Plessy v. Ferguson', 1896], ['Marbury', 'Marbury v. Madison', 1803], ['McCulloch', 'McCulloch v. Maryland', 1819], ['Gibbons', 'Gibbons v. Ogden', 1824, /commerce|Ogden|steamboat/],
    ['Miranda', 'Miranda v. Arizona', 1966], ['Gideon', 'Gideon v. Wainwright', 1963], ['Mapp', 'Mapp v. Ohio', 1961], ['Katz', 'Katz v. United States', 1967], ['Chevron', 'Chevron U', 1984, /deference|agenc|statut|Loper|\bv\./],
    ['Loper Bright', 'Loper Bright', 2024], ['Dobbs', 'Dobbs v. Jackson', 2022], ['Lemon', 'Lemon v. Kurtzman', 1971, /Establishment|religio|Kurtzman|test/], ['Kelo', 'Kelo v. New London', 2005], ['Obergefell', 'Obergefell v. Hodges', 2015],
    ['Griswold', 'Griswold v. Connecticut', 1965], ['Korematsu', 'Korematsu v. United States', 1944], ['Wickard', 'Wickard v. Filburn', 1942], ['Tinker', 'Tinker v. Des Moines', 1969], ['Brandenburg', 'Brandenburg v. Ohio', 1969],
    ['Schenck', 'Schenck v. United States', 1919], ['Youngstown', 'Youngstown', 1952, /seiz|steel|Sawyer|executive|President/], ['Batson', 'Batson v. Kentucky', 1986], ['Bivens', 'Bivens v. Six Unknown', 1971], ['Furman', 'Furman v. Georgia', 1972],
    ['Bruen', 'New York State Rifle', 2022], ['Heller', 'District of Columbia v. Heller', 2008, /Second Amendment|firearm|handgun|\bgun/], ['Citizens United', 'Citizens United v.', 2010], ['Grutter', 'Grutter v. Bollinger', 2003],
    ['Bakke', 'Regents of the University of California v. Bakke', 1978], ['Windsor', 'United States v. Windsor', 2013, /marriage|DOMA|Defense of Marriage|Obergefell/], ['Loving', 'Loving v. Virginia', 1967, /marriage|interracial|racial|miscegenation/],
    ['Glucksberg', 'Washington v. Glucksberg', 1997], ['Cruzan', 'Cruzan', 1990], ['Humphrey’s Executor', 'Humphrey’s Executor', 1935], ["Humphrey's Executor", "Humphrey's Executor", 1935], ['Mistretta', 'Mistretta v. United States', 1989],
    ['Schechter', 'A.L.A. Schechter', 1935], ['Plyler', 'Plyler v. Doe', 1982], ['Lujan', 'Lujan v. Defenders', 1992], ['Boumediene', 'Boumediene v. Bush', 2008], ['Hamdi', 'Hamdi v. Rumsfeld', 2004], ['Hamdan', 'Hamdan v. Rumsfeld', 2006],
    ['Quirin', 'Ex parte Quirin', 1942], ['Milligan', 'Ex parte Milligan', 1866], ['Palko', 'Palko v. Connecticut', 1937], ['Euclid', 'Village of Euclid', 1926, /zoning|land use|police power|Ambler/], ['Nollan', 'Nollan v. California', 1987],
    ['Dred Scott', 'Dred Scott v. Sandford', 1857], ['Terry', 'Terry v. Ohio', 1968, /stop|frisk|suspicion|Fourth Amendment/], ['Gitlow', 'Gitlow v. New York', 1925], ['Hustler', 'Hustler Magazine', 1988, /Falwell|parody|speech|First Amendment/],
    ['Zelman', 'Zelman v. Simmons-Harris', 2002], ['Engel', 'Engel v. Vitale', 1962, /prayer|school|Establishment/], ['Schempp', 'School District of Abington', 1963], ['Everson', 'Everson v. Board', 1947], ['Chadha', 'Immigration and Naturalization Service v. Chadha', 1983],
    ['Bowsher', 'Bowsher v. Synar', 1986], ['Wong Kim Ark', 'United States v. Wong Kim Ark', 1898], ['Yick Wo', 'Yick Wo v. Hopkins', 1886], ['Seminole Tribe', 'Seminole Tribe of Florida v. Florida', 1996], ['Pennhurst', 'Pennhurst State School', 1984],
    ['Ex parte Young', 'Ex parte Young', 1908], ['Curtiss-Wright', 'United States v. Curtiss-Wright', 1936], ['Yoder', 'Wisconsin v. Yoder', 1972], ['Bostock', 'Bostock v. Clayton', 2020], ['Rucho', 'Rucho v. Common Cause', 2019],
    ['Carolene Products', 'United States v. Carolene Products', 1938], ['Sullivan', 'New York Times Co. v. Sullivan', 1964, /actual malice|libel|defamation|New York Times/], ['Chaplinsky', 'Chaplinsky v. New Hampshire', 1942],
    ['Hans', 'Hans v. Louisiana', 1890, /sovereign immunity|Eleventh Amendment/], ['Darby', 'United States v. Darby', 1941, /commerce|Fair Labor|Tenth/], ['Munn', 'Munn v. Illinois', 1877], ['Shelby County', 'Shelby County v. Holder', 2013]];
  let NICK_RES = null;
  function nickIndex(I) {   // resolve each short name to an exact case in the index; the ones the index lacks are dropped
    if (NICK_RES) return NICK_RES;
    const pool = [...I.byId.values()], m = new Map(), keep = [];
    for (const [short, prefix, year, ctx] of NICK) {
      const e = pool.find(x => x[3] === year && x[1].replace(/’/g, "'").startsWith(prefix.replace(/’/g, "'")));
      if (e) { m.set(short, { e, ctx }); keep.push(short.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')); }
    }
    return NICK_RES = { m, rx: keep.length ? new RegExp(String.raw`(?<![A-Za-z0-9'’.\-])(?:${keep.sort((a, b) => b.length - a.length).join('|')})(?![A-Za-z0-9\-])(?!\s+(?!Court|Era|Test|Doctrine|Framework|Standard|Decision|Opinion|Warnings?|Rights?|Rule|Line|Deference|Majority|Dissent|Holding|Analysis|Approach|Factors?|Balancing)[A-Z][a-z]+\b)`, 'g') : null };
  }
  const LOWER_RX = /\b\d{1,3}\s+(?:F\.\s?Supp\.(?:\s?[23]d)?|F\.\s?App['’]x|F\.\s?(?:2d|3d|4th)|F\.)\s+\d{1,4}\b(?:\s*,\s*\d{1,4}(?:[–-]\d{1,4})?)?(?:\s*\((?:[^)]{0,40}?(?:Cir\.|D\.|Dist\.|Ct\.|Cl\.)[^)]{0,30}?)\))?/g;
  const LOWER_TAIL = new RegExp('^[\\s,]*' + LOWER_RX.source);

  function extract(text, I) {
    const found = new Map();   // case id -> {e, n, how, warn, snippet}
    const unmatched = [], pins = [], nameRanges = [], lower = [], lowerSeen = new Set();
    const put = (e, how, warn, snip) => {
      const f = found.get(e[0]) || { e, n: 0, how: new Set(), warn: null, snip };
      f.n++; f.how.add(how); if (warn && !f.warn) f.warn = warn; found.set(e[0], f);
    };
    const conflict = (shown, cands) => unmatched.push({ shown, why: 'Several Supreme Court records share this page. Check the case name and docket.', cands });
    const usedCite = new Set();   // reporter cites tied to a case name (so they are not counted twice)
    const norm = s => s.replace(/\s+/g, ' ').trim();
    const citeAt = (s, from) => {   // a reporter cite right after a case name: ", 410 U.S. 113" / ", 597 U. S. 215 (2022)"
      const tail = s.slice(from, from + 60);
      const m = /^[\s,]*(?:\d{1,3}\s+U\.\s?S\.?(?:\s*\(\d+\s+[A-Z][a-z]+\.?\))?\s+\d{1,4}|\d{1,3}\s+S\.\s?Ct\.\s+\d{1,4})/.exec(tail);
      return m ? { raw: norm(m[0].replace(/^[\s,]+/, '')), end: from + m[0].length } : null;
    };
    const citeKey = raw => { const m = /^(\d+)\s+U\.\s?S\.?(?:\s*\([^)]*\))?\s+(\d+)$/.exec(raw); if (m) return m[1] + ' U.S. ' + m[2]; const n = /^(\d+)\s+S\.\s?Ct\.\s+(\d+)$/.exec(raw); return n ? n[1] + ' S. Ct. ' + n[2] : null; };
    // 1) names ("Roe v. Wade"), with the reporter cite that follows them when there is one
    for (const m of text.matchAll(NAME_RX)) {
      let p1 = m[1].replace(SIGNALS, '').trim(), p2 = m[2].trim().replace(/[.,]+$/, '');
      if (!p1 || p1.split(/\s+/).length > 9) continue;
      const k = I.first(p1) + '|' + I.first(p2);
      const end = m.index + m[0].length, cite = citeAt(text, end);
      { const sb = [...m[1].matchAll(/[.!?]\s+(?=[A-Z])/g)].pop(); nameRanges.push([m.index + (sb ? sb.index + sb[0].length : 0), end]); }   // a name run can swallow the end of the previous sentence
      const lc = !cite && LOWER_TAIL.exec(text.slice(end, end + 120));
      if (lc) { lower.push({ shown: norm(p1 + ' v. ' + p2), cite: norm(lc[0].replace(/^[\s,]+/, '')) }); lowerSeen.add(norm(lc[0].replace(/^[\s,]+/, '')).split(/\s*,/)[0]); continue; }
      const year = (/^\s*(?:,\s*[\d, a-z.]+)?\s*\((?:[^)]{0,30}?)(\d{4})\)/.exec(text.slice(cite ? cite.end : end, (cite ? cite.end : end) + 60)) || [])[1];
      let cands = I.key.get(k) || [];
      const shown = norm(p1 + ' v. ' + p2);
      if (cite) {
        const ck = citeKey(cite.raw), e = ck && I.byCite.get(ck);
        usedCite.add(cite.end);
        const shared = I.shared.get(ck);
        if (shared) {
          const named = shared.filter(x => norm(x[1]).toLowerCase() === shown.toLowerCase());
          if (named.length === 1) put(named[0], 'cite');
          else conflict(shown + ', ' + cite.raw, shared);
          continue;
        }
        if (e) {
          const name = e[1].toLowerCase();
          const ok = cands.includes(e) || I.first(e[1].split(/\s+v\.\s+/)[0]) === I.first(p1) || I.first(e[1].split(/\s+v\.\s+/)[1] || '') === I.first(p2);
          put(e, 'cite', ok ? null : `The text names “${shown}”, but ${cite.raw} is ${e[1]}.`);
        } else if (cands.length === 1) put(cands[0], 'name', null);   // cited by a reporter page the index lacks (recent cases), but the name is unique
        else unmatched.push({ shown: shown + ', ' + cite.raw, why: 'Citation not in the Supreme Court cases on this site' + (cands.length ? '' : '.'), cands: cands.slice(0, 3) });
        continue;
      }
      if (year) cands = cands.filter(e => Math.abs(e[3] - +year) <= 1);
      if (cands.length === 1) put(cands[0], 'name');
      else if (cands.length > 1) unmatched.push({ shown, why: 'Several cases share this name; add the reporter citation.', cands: cands.slice(0, 4) });
      else if (!/^(?:In re|Ex parte)\b/.test(p1) || true) unmatched.push({ shown, why: 'Not found among the Supreme Court cases here (it may be a lower-court or state case).', cands: [] });
    }
    // 2) bare reporter cites (U.S. and S. Ct.) not tied to a name above
    for (const rx of [CITE_RX, SCT_RX]) for (const m of text.matchAll(rx)) {
      const raw = norm(m[0]); if (usedCite.has(m.index + m[0].length)) continue;
      const ck = citeKey(raw), e = ck && I.byCite.get(ck);
      if (I.shared.has(ck)) conflict(raw, I.shared.get(ck));
      else if (e) put(e, 'cite'); else if (rx === CITE_RX) unmatched.push({ shown: raw, why: 'Citation not in the Supreme Court cases on this site (slip opinion or not indexed).', cands: [] });
    }
    // A page estimate alone cannot identify a case for a table of authorities.
    // Require an earlier full cite, a unique start and a later boundary.
    const full = text.matchAll(CITE_RX), prior = new Set();
    let next = full.next().value;
    for (const m of text.matchAll(PIN_RX)) {
      while (next && next.index < m.index) {
        prior.add(citeKey(norm(next[0])));
        next = full.next().value;
      }
      const list = I.vol.get(+m[1]) || [], pin = +m[2];
      const end = list.findIndex(([page]) => page >= pin);
      const before = end > 0 ? list[end - 1] : null;
      if (before && list[end][0] > pin && list[end - 2]?.[0] !== before[0] &&
          prior.has(+m[1] + ' U.S. ' + before[0])) {
        put(before[1], 'short');
        pins.push(m[0]);
      } else {
        unmatched.push({ shown: norm(m[0]), why: 'Check the page and supply the full citation before this short form.',
          cands: before && list[end][0] > pin ? [before[1]] : [] });
      }
    }
    // 4) well-known short names ("Roe", "Lochner"), only when not already part of a full name above
    const NK = nickIndex(I);
    if (NK.rx) for (const m of text.matchAll(NK.rx)) {
      if (nameRanges.some(([a, b]) => m.index >= a && m.index < b)) continue;
      if (/^\s+v\./.test(text.slice(m.index + m[0].length, m.index + m[0].length + 6))) continue;
      const nk = NK.m.get(m[0]); if (nk.ctx && !nk.ctx.test(text)) continue;
      put(nk.e, 'nick');
    }
    for (const m of text.matchAll(LOWER_RX)) {   // lower-court cites not tied to a name above
      const c = norm(m[0]), key = c.split(/\s*,/)[0]; if (lowerSeen.has(key)) continue;
      lowerSeen.add(key); lower.push({ shown: '', cite: c });
    }
    const lowerKeys = new Set(lower.map(l => l.cite.split(/\s*,/)[0].replace(/\s*\(.*$/, '')));
    const other = [...new Set([...text.matchAll(OTHER_RX)].map(m => norm(m[0])))].filter(c => !lowerKeys.has(c));
    // unmatched: merge duplicates
    const um = new Map(); for (const u of unmatched) { const e = um.get(u.shown) || Object.assign({ n: 0 }, u); e.n++; um.set(u.shown, e); }
    const unm = [...um.values()].filter(u => ![...found.values()].some(f => u.shown.startsWith(f.e[1])));
    return { found: [...found.values()], unmatched: unm, other, lower, pins: pins.length };
  }

  function statusOf(id, cite, OV, ctr) {
    const out = [];
    for (const p of (OV.byId.get(id) || (CI.byCite.get(cite)?.[0] === id && OV.byCite.get(cite)) || [])) out.push({ kind: p.p ? 'part' : 'over', by: p.g, year: p.g[3] || p.y, v: p.v, via: p.via });
    const c = ctr && (ctr.c ? ctr.c[id] : ctr[id]);
    return { over: out, citator: c || null };
  }
  function ovIndex(O) {
    const byId = new Map(), byCite = new Map();
    for (const p of O.pairs) {
      for (const [m, k] of [[byId, p.o[0]], [byCite, p.o[2]]]) if (k) { if (!m.has(k)) m.set(k, []); m.get(k).push(p); }
    }
    return { byId, byCite, flag: new Set(O.flag || []) };
  }
  const caseHref = id => '#/case/' + id;
  const badge = st => {
    if (!st.over.length) return '<span class="rc-badge ok" title="No overruling of this decision is recorded in this site’s data. Not a substitute for a citator.">No overruling on record</span>';
    return st.over.map(o => `<span class="rc-badge ${o.kind === 'over' ? 'bad' : 'warn'}" title="${o.via ? `Stated in a later opinion, ${esc(o.via[1])} (${esc(o.via[3])})` : o.v === 2 ? 'Confirmed in the overruling opinion’s text' : 'Listed by the Constitution Annotated table of overruled decisions'}">${o.kind === 'over' ? 'Overruled by' : 'Overruled in part by'} ${esc(o.by[1])} (${esc(o.year)})</span>`).join(' ');
  };
  // citator flags (scripts/build_citator.py): s = r red (verified overruled; shown by the status badge above), o limited or abrogated, y questioned, g followed
  const CIT_LABEL = { o: 'Citator: limited or abrogated', y: 'Citator: questioned', g: 'Citator: followed' };
  const ctrBadge = c => {
    if (!c || !CIT_LABEL[c.s]) return '';
    const f = (c.f || [])[0], tip = f ? `${f[2] || ''}: “${String(f[3] || '').slice(0, 220)}”` : '';
    return `<span class="rc-badge cit" title="${esc(tip || 'Read from later majority opinions, 1893–2020; see the case page')}">${esc(CIT_LABEL[c.s])}</span>`;
  };
  const loadCitator = years => loadGlobal('citator-index', 'CITATOR_INDEX').catch(() => []).then(ix => Promise.all(years.filter(y => (ix || []).includes(String(y))).map(y => loadScript('data/citator/' + y + '.js').catch(() => {})))).then(() => window.CITATOR || null);

  const EXAMPLE = `The Court's modern approach to unenumerated rights rests on Washington v. Glucksberg, 521 U.S. 702, 720-21 (1997), and earlier on Roe v. Wade, 410 U.S. 113 (1973). See also Planned Parenthood v. Casey, 505 U.S. 833, 851 (1992); Dobbs v. Jackson Women's Health Organization, 597 U.S. 215 (2022). On the separation of powers, Humphrey's Executor v. United States, 295 U.S. 602 (1935), remains the starting point, as do Marbury v. Madison, 5 U.S. 137 (1803), and Lemon v. Kurtzman, 403 U.S. 602, 612-13 (1971). Cf. Chevron U.S.A. v. Natural Resources Defense Council, 467 U.S. 837, 843 (1984); 410 U.S. at 153.`;

  function viewCheck() {
    app().innerHTML = `<div class="fade-in"><div class="page-head">
      <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/ask">Tools</a><span>/</span><span>Check a brief</span></div>
      <h1>Check a brief</h1>
      <p>Paste the text of a brief, memo or paper. The checker lists the cases, statutes and regulations it cites, shows which cases have been overruled, compares quotations and page numbers with the opinions, and suggests cases that are often cited together with yours. It runs entirely in your browser: nothing you paste is uploaded or stored.</p>${window.LexCore?.toolTabs ? LexCore.toolTabs('check') : ''}</div>
      <section class="section" style="padding-top:12px">
        <label for="rc-text" class="rc-lab">Text to check</label>
        <textarea id="rc-text" class="rc-text" rows="10" spellcheck="false" placeholder="Paste text with citations such as “Marbury v. Madison, 5 U.S. 137 (1803)” or “410 U.S. at 153”…"></textarea>
        <div class="rc-actions"><button class="btn btn-primary" id="rc-go">Check authorities</button><button class="btn btn-ghost" id="rc-ex">Try an example</button><button class="btn btn-ghost" id="rc-clear">Clear</button><span class="muted-line" id="rc-note"></span></div>
        <div id="rc-out"></div>
      </section></div>`;
    const ta = $('rc-text'), out = $('rc-out');
    $('rc-ex').onclick = () => { ta.value = EXAMPLE; run(); };
    $('rc-clear').onclick = () => { ta.value = ''; out.innerHTML = ''; $('rc-note').textContent = ''; ta.focus(); };
    $('rc-go').onclick = run;
    ta.addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') run(); });
    let busy = 0;
    function run() {
      const text = ta.value; if (!text.trim()) { out.innerHTML = '<p class="muted-line">Paste some text first.</p>'; return; }
      const tok = ++busy; out.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading the case index…</p></div>';
      Promise.all([loadGlobal('caseindex', 'CASE_INDEX'), loadGlobal('overruled', 'OVERRULED'), loadGlobal('precedents-index', 'PRECEDENTS_INDEX').catch(() => [])]).then(([ix, O, PI]) => {
        if (tok !== busy || !$('rc-out')) return;
        const I = caseIndex(ix), OV = ovIndex(O), R = extract(text, I);
        return loadCitator([...new Set(R.found.map(f => f.e[3]))]).then(ctr => { if (tok === busy && $('rc-out')) render(R, I, OV, ctr, PI || []); });
      }).catch(e => { out.innerHTML = `<p class="muted-line">${esc(e.message)}. Check your connection and try again.</p>`; });
    }
    function render(R, I, OV, ctr, PI) {
      const rows = R.found.map(f => ({ f, st: statusOf(f.e[0], f.e[2], OV, ctr) })).sort((a, b) => (b.st.over.length > 0) - (a.st.over.length > 0) || b.f.n - a.f.n || (b.f.e[3] - a.f.e[3]));
      const bad = rows.filter(r => r.st.over.length).length, warns = rows.filter(r => r.f.warn).length;
      const how = f => [...f.how].map(h => h === 'cite' ? 'citation' : h === 'name' ? 'case name' : h === 'nick' ? 'short name' : 'short cite').join(', ');
      $('rc-note').textContent = `${fmt(text_len())} characters checked in this browser.`;
      function text_len() { return ta.value.length; }
      out.innerHTML = `
        <div class="rc-summary"><div><b>${rows.length}</b><span>authorities matched</span></div><div class="${bad ? 'bad' : ''}"><b>${bad}</b><span>overruled${bad ? ' (see below)' : ''}</span></div><div><b>${R.unmatched.length}</b><span>not matched</span></div>${warns ? `<div class="warn"><b>${warns}</b><span>to double-check</span></div>` : ''}</div>
        ${rows.length ? `<h2 class="rc-h">Table of authorities</h2>
        <div class="rc-tools"><button class="btn btn-ghost btn-sm" id="rc-copy">Copy as text</button><button class="btn btn-ghost btn-sm" id="rc-csv">Download CSV</button></div>
        <div class="st-scroll"><table class="st-table ov-table rc-table"><thead><tr><th>Authority</th><th>Citation</th><th>Year</th><th>Times</th><th>Status</th></tr></thead><tbody>
        ${rows.map(({ f, st }) => `<tr class="${st.over.length ? 'rc-bad' : ''}"><td data-l="Authority"><a href="${caseHref(f.e[0])}">${esc(f.e[1])}</a>${f.warn ? `<div class="rc-warn">⚠ ${esc(f.warn)}</div>` : ''}</td><td data-l="Citation">${esc(f.e[2] || '—')}</td><td data-l="Year">${esc(f.e[3])}</td><td data-l="Times">${f.n}<span class="rc-how"> (${esc(how(f))})</span></td><td data-l="Status">${badge(st)} ${ctrBadge(st.citator)}</td></tr>`).join('')}
        </tbody></table></div>` : '<p class="muted-line">No Supreme Court cases were recognized. Check that citations include the reporter (for example “410 U.S. 113”) or a full case name with “v.”.</p>'}
        ${R.unmatched.length ? `<h2 class="rc-h">Not matched</h2><p class="muted-line">These look like citations but are not among the ${fmt(I.byId.size)} Supreme Court cases here, or are ambiguous. Lower-court and statutory references are reviewed separately when data is available.</p>
          <ul class="mini-list rc-un">${R.unmatched.map(u => `<li><span class="t">${esc(u.shown)}${u.n > 1 ? ` ×${u.n}` : ''}</span><div class="m">${esc(u.why)}${u.cands.length ? ' Possible: ' + u.cands.map(e => `<a href="${caseHref(e[0])}">${esc(e[1])}${e[2] ? ', ' + esc(e[2]) : ''}</a>`).join('; ') : ''}</div></li>`).join('')}</ul>` : ''}
        ${R.lower.length ? `<div id="rc-lower"><h2 class="rc-h">Lower-court cases (not checked)</h2><p class="muted-line">Federal court of appeals and district court citations. This checker verifies Supreme Court cases only, so these are listed for your own cite-check.</p>
          <ul class="mini-list rc-un">${R.lower.map(l => `<li><span class="t">${l.shown ? esc(l.shown) + ', ' : ''}${esc(l.cite)}</span></li>`).join('')}</ul></div>` : ''}
        ${R.other.length ? `<p class="muted-line">Other reporters found, not checked: ${R.other.slice(0, 20).map(esc).join('; ')}${R.other.length > 20 ? '…' : ''}.</p>` : ''}
        <div id="rc-more"></div>
        <div id="rc-also"></div>
        <p class="ov-legend">Status uses this site’s overruled-precedents data (Constitution Annotated table, checked against opinion text where marked). A case shown as “No overruling on record” may still have been limited, distinguished or abrogated by statute: confirm every authority in a citator before relying on it.${ctr ? ' “Citator” flags are read from the sentences of later majority opinions (1893–2020) and are a lead to check, not a verdict.' : ''}</p>`;
      const plain = () => rows.map(({ f, st }) => `${f.e[1]}, ${f.e[2] || 'n.c.'} (${f.e[3]})${st.over.length ? ' [' + st.over.map(o => (o.kind === 'over' ? 'overruled by ' : 'overruled in part by ') + o.by[1]).join('; ') + ']' : ''}`).join('\n');
      if ($('rc-copy')) {
        $('rc-copy').onclick = () => navigator.clipboard.writeText(plain()).then(() => toast('Table of authorities copied'));
        $('rc-csv').onclick = () => download('table-of-authorities.csv', '﻿authority,citation,year,times,status\n' + rows.map(({ f, st }) => [f.e[1], f.e[2], f.e[3], f.n, st.over.length ? st.over.map(o => (o.kind === 'over' ? 'Overruled by ' : 'Overruled in part by ') + o.by[1]).join('; ') : 'No overruling on record'].map(x => '"' + String(x == null ? '' : x).replace(/"/g, '""') + '"').join(',')).join('\n'), 'text/csv');
      }
      also(R, I, OV, PI);
      more(R, I);
    }
    // Second pass (app-briefcheck.js): pin cites, quotations against opinion text, court of appeals cites, U.S. Code links
    function more(R, I) {
      const tok = busy, text = ta.value;
      loadScript('app-briefcheck.js').then(() => {
        const el = $('rc-more'); if (tok !== busy || !el || !window.LexBriefCheck) return;
        LexBriefCheck.mount(el, text, R, I, { loadScript, caseHref, alive: () => tok === busy && !!$('rc-more') });
        // Third pass (app-briefcheck-more.js): quotations from other sources, section lookups, state court cites
        const box = document.createElement('div'); el.append(box);
        Promise.all([loadScript('app-writer-sources.js'), loadScript('app-briefcheck-more.js')]).then(() => { if (tok === busy && $('rc-more')) window.LexBriefMore.mount(box, text, I, { alive: () => tok === busy && !!$('rc-more') }); }).catch(() => {});
      }).catch(() => {});
    }
    // "Also consider": cases the pasted authorities cite, are cited with, or are cited by (alsoInto, below)
    function also(R, I, OV, PI) {
      const el = $('rc-also'); if (!el || !R.found.length) return;
      const tok = busy;
      alsoInto(el, R.found.map(f => f.e[0]), I, OV, PI, () => tok !== busy || !$('rc-also'),
        { who: 'your authorities', intro: 'Supreme Court cases that your authorities cite, that are cited together with them, or that cite them. Ranked by how many of your authorities point to each. Suggestions, not recommendations: read each before citing.' });
    }
  }

  /* ---------------------------------------------------------------- Data & feeds page */
  const DL = [
    ['articles.csv', 'Articles (metadata only)', 'Title, authors, journal, volume, issue, year, link, topics and citation count for every indexed article. No abstracts or full text: those belong to the journals.', 'Article metadata gathered from the journals’ public repositories; citation counts from OpenAlex (CC0).'],
    ['cases.csv', 'Supreme Court cases', 'Every case: name, citation, Term, decision date, docket, issue tags and the case that overruled it, if any.', 'Supreme Court Database (Spaeth et al.), U.S. Reports citations and the site’s overruled-precedents data. Opinions are public domain.'],
    ['overruled.csv', 'Overruled precedents (CSV)', 'Every overruled and overruling pair, with Term, Court, issue area and whether the overruling opinion’s text confirms it.', 'Congress.gov Constitution Annotated table (CRS, public domain), cross-checked with the Supreme Court Database and opinion text.'],
    ['overruled.json', 'Overruled precedents (JSON)', 'The same pairs as JSON.', 'As above.'],
    ['trends.csv', 'Trends across Terms (CSV)', 'Per Term: cases, unanimity %, 5–4 decisions, liberal %, reversal %, precedents altered and state or local laws struck down.', 'Supreme Court Database (Spaeth et al.), Version 2026 Release 01 and Legacy Release 07.'],
    ['trends.json', 'Trends across Terms (JSON)', 'The same series as JSON, with column names.', 'As above.']
  ];
  const kb = n => n > 1e6 ? (n / 1e6).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1000)) + ' KB';
  function viewData() {
    app().innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    Promise.all([loadGlobal('downloads', 'DOWNLOADS').catch(() => ({})), loadGlobal('feeds', 'FEEDS').catch(() => null)]).then(([D, F]) => {
      if (!/^#\/data/.test(window.lcRoute())) return;
      const DF = D.files || D, ver = D.version || '', vdate = D.date ? new Date(D.date + 'T12:00:00').toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' }) : '';
      const ttl = 'Lex Constitutio open data: Supreme Court cases, overruled precedents, Term trends and constitutional law article metadata';
      const cite = `Lex Constitutio, ${ttl} (version ${ver}, ${vdate}), https://lexconstitutio.com/#/data`;
      const bib = `@misc{lexconstitutio_data_${ver.replace(/\./g, '_')},\n  author = {{Lex Constitutio}},\n  title = {{${ttl}}},\n  version = {${ver}},\n  year = {${(D.date || '').slice(0, 4)}},\n  url = {https://lexconstitutio.com/#/data}\n}`;
      const abs = p => 'https://lexconstitutio.com/' + p;
      const feeds = (F && F.feeds) || [];
      const main = feeds.filter(f => !/^(topic|author)-/.test(f.id)), topics = feeds.filter(f => /^topic-/.test(f.id)), authors = feeds.filter(f => /^author-/.test(f.id));
      const frow = f => `<li><a href="feeds/${esc(f.id)}.xml" target="_blank" rel="noopener">${esc(f.title.replace(/^Lex Constitutio: /, ''))}</a> <span class="muted-line">${f.n} items</span> <button class="btn btn-ghost btn-sm" data-copy="${esc(abs('feeds/' + f.id + '.xml'))}">Copy feed address</button></li>`;
      app().innerHTML = `<div class="fade-in"><div class="prose">
        <div class="crumbs"><a href="#/">Home</a><span>/</span><span>Data &amp; feeds</span></div>
        <h1>Data &amp; feeds</h1>
        <p>Free downloads of the site’s data, and feeds to follow new articles and decisions in a feed reader (no account or email needed).</p>${window.LexCore?.toolTabs ? LexCore.toolTabs('data') : ''}
        <h2>Downloads</h2>
        <div class="st-scroll"><table class="st-table ov-table"><thead><tr><th>File</th><th>What it holds</th><th>Rows</th><th>Size</th><th>Sources</th></tr></thead><tbody>
        ${DL.map(([f, t, d, s]) => { const info = DF[f] || {}; return `<tr><td data-l="File"><a href="downloads/${f}" download>${esc(t)}</a><div class="m">${f}${info.v ? ` · version ${esc(info.v)}` : ''}</div></td><td data-l="Holds">${esc(d)}</td><td data-l="Rows">${info.rows != null ? fmt(info.rows) : '—'}</td><td data-l="Size">${info.bytes ? kb(info.bytes) : '—'}</td><td data-l="Sources">${esc(s)}</td></tr>`; }).join('')}
        </tbody></table></div>
        ${ver ? `<h2>Version and how to cite</h2>
        <p>These files are version <b>${esc(ver)}</b> (${esc(vdate)}). A new version is made only when a file's contents change; each file above shows the version in which it last changed.</p>
        <div class="dv-cite"><p class="dv-cite-text">${esc(cite)}</p>
        <div class="dv-cite-btns"><button class="btn btn-ghost btn-sm" data-copy="${esc(cite)}" data-what="Citation">Copy citation</button><button class="btn btn-ghost btn-sm" data-copy="${esc(bib)}" data-what="BibTeX">Copy BibTeX</button><a class="btn btn-ghost btn-sm" href="downloads/CITATION.cff" download>CITATION.cff</a><a class="btn btn-ghost btn-sm" href="downloads/versions.json" download>All versions (JSON)</a></div></div>
        <p class="muted-line">If you use the case or trends files, cite the Supreme Court Database as well.</p>
        ${(D.history || []).length ? `<details${(D.history || []).length < 2 ? '' : ' open'}><summary>Change notes</summary><ul class="dv-notes">${D.history.map(h => `<li><b>${esc(h.v)}</b> <span class="muted-line">${esc(h.date)}</span><ul>${(h.notes || []).map(n => `<li>${esc(n)}</li>`).join('')}</ul></li>`).join('')}</ul></details>` : ''}` : ''}
        <h2>Credits and license</h2>
        <ul>
          <li><b>Supreme Court Database</b> (Harold J. Spaeth et al., Washington University Law): case identifiers, Terms, dates, issue areas, votes and precedent-alteration codes. Cite it if you use the case or trends files.</li>
          <li><b>Constitution Annotated</b> (Congressional Research Service, Library of Congress): the table of overruled decisions. A U.S. government work, public domain.</li>
          <li><b>OpenAlex</b>: article citation counts, released under CC0.</li>
          <li><b>Caselaw Access Project</b> (Harvard Law School Library) and <b>CourtListener</b> (Free Law Project): the citation graph behind case pages. Not redistributed here as a file.</li>
          <li><b>Oyez</b> text is CC BY-NC and is not included in any download. Article abstracts and full texts are not included either; they remain with their publishers.</li>
        </ul>
        <p>The compilation (matching, checking and layout) is Lex Constitutio’s. Use it freely for research and teaching with credit to <em>Lex Constitutio</em> and the sources above; the sources’ own terms apply to their parts.</p>
        <h2>Feeds</h2>
        <p>Atom feeds, updated whenever the site’s data is refreshed. Paste an address into any feed reader.</p>
        ${main.length ? `<ul class="rc-feeds">${main.map(frow).join('')}</ul>` : '<p class="muted-line">No feeds available.</p>'}
        ${topics.length ? `<details><summary>One feed per topic (${topics.length})</summary><ul class="rc-feeds">${topics.map(frow).join('')}</ul></details>` : ''}
        ${authors.length ? `<details><summary>One feed per frequent author (${authors.length})</summary><p class="muted-line">Authors with 15 or more articles in the index. Other authors’ pages have no feed.</p><ul class="rc-feeds">${authors.map(frow).join('')}</ul></details>` : ''}
      </div></div>`;
      app().querySelectorAll('[data-copy]').forEach(b => b.onclick = () => navigator.clipboard.writeText(b.dataset.copy).then(() => toast((b.dataset.what || 'Feed address') + ' copied')));
    });
  }

  /* ---------------------------------------------------------------- articles lookup */
  let ART = null;
  const arts = () => ART || (window.CL_DATA ? (ART = new Map(window.CL_DATA.articles.map(a => [a.id, a]))) : new Map());
  const journals = () => new Map(((window.CL_DATA || window.ARTICLE_PREVIEW || {}).journals || []).map(j => [j.id, j.name]));
  const topicNames = () => new Map(((window.CL_DATA || window.ARTICLE_PREVIEW || {}).topics || []).map(t => [t.id, t.name]));
  const csvCell = x => '"' + String(x == null ? '' : x).replace(/"/g, '""') + '"';

  /* ---------------------------------------------------------------- My list: folders and exports */
  const FK = 'cl-folders';
  const folders = () => { const f = store.get(FK, null); return f && f.names ? f : { names: [], of: {} }; };
  let curFolder = '*';   // '*' all, '' unfiled, or a folder name
  const inFolder = (items, of, folder) => items.filter(a => folder === '*' || (of[a.id] || '') === folder);
  const issued = year => /^\d{4}$/.test(year) ? { 'date-parts': [[Number(year)]] } : undefined;
  function articleCSL(items) {
    return exportRows(items).map(({ a, journal, topics }) => ({
      id: String(a.id), type: 'article-journal', title: a.t,
      author: (a.a || []).map(literal => ({ literal })),
      'container-title': journal, volume: a.v || undefined, issue: a.i || undefined,
      page: a.fp && a.lp && a.lp !== a.fp ? a.fp + '-' + a.lp : a.fp || undefined,
      DOI: a.doi || undefined, issued: issued(a.y), URL: a.u || undefined, keyword: topics || undefined
    }));
  }
  function downloadArticles(items) {
    download('conlaw-articles.json', JSON.stringify(articleCSL(items), null, 2), 'application/vnd.citationstyles.csl+json');
  }

  // Preserve the original citation even when no reporter volume or page is known.
  function caseFile(items, format) {
    const rows = items.filter(x => x.c).map(x => {
      const m = /^(\d+)\s+U\.\s*S\.\s+(\d+)\b/.exec(x.cit || '');
      return {
        id: 'scotus-' + x.c, type: 'legal_case', title: x.n, authority: 'Supreme Court of the United States',
        'container-title': m ? 'U.S.' : undefined, volume: m?.[1], page: m?.[2], note: x.cit || undefined,
        issued: issued(x.y), URL: location.origin + location.pathname + '#/case/' + encodeURIComponent(x.c)
      };
    });
    if (format === 'csl') return JSON.stringify(rows, null, 2);
    const line = s => String(s).replace(/[\r\n]+/g, ' ');
    if (format === 'ris') return rows.map(r => [
      'TY  - CASE', 'TI  - ' + line(r.title), 'PB  - ' + r.authority,
      r.issued && 'PY  - ' + r.issued['date-parts'][0][0],
      r.volume && 'VL  - ' + r.volume, r.page && 'SP  - ' + r.page,
      r['container-title'] && 'T2  - ' + r['container-title'], r.note && 'N1  - ' + line(r.note),
      'UR  - ' + r.URL, 'ER  - '
    ].filter(Boolean).join('\r\n')).join('\r\n\r\n') + '\r\n';
    const tex = s => line(s).replace(/[\\{}%$#&_~^]/g, c => ({
      '\\': '\\textbackslash{}', '~': '\\textasciitilde{}', '^': '\\textasciicircum{}'
    })[c] || '\\' + c);
    return rows.map((r, i) => {
      const fields = { title: '{' + tex(r.title) + '}', howpublished: r.note && tex(r.note),
        year: r.issued?.['date-parts'][0][0], url: r.URL };
      return '@misc{' + r.id.replace(/[^a-z0-9-]/gi, '') + '-' + (i + 1) + ',\n' +
        Object.entries(fields).filter(([, v]) => v).map(([k, v]) => '  ' + k + ' = {' + v + '}').join(',\n') + '\n}';
    }).join('\n\n');
  }
  function exportRows(items) {
    const J = journals(), T = topicNames(), F = folders();
    return items.map(a => ({ a, folder: F.of[a.id] || '', journal: J.get(a.j) || a.j, topics: (a.tp || []).map(t => T.get(t) || t).join('; ') }));
  }
  function toCSV(items) {
    const rows = exportRows(items);
    return '﻿title,authors,journal,year,volume,issue,url,folder,topics,citations\n' + rows.map(({ a, folder, journal, topics }) =>
      [a.t, (a.a || []).join('; '), journal, a.y, a.v, a.i, a.u, folder, topics, a.c != null && !a.rv && !a.cx ? a.c : ''].map(csvCell).join(',')).join('\n');
  }
  function toRIS(items) {
    return exportRows(items).map(({ a, folder, journal, topics }) => ['TY  - JOUR', ...(a.a || []).map(n => 'AU  - ' + n), 'TI  - ' + a.t, 'JO  - ' + journal, a.v ? 'VL  - ' + a.v : '', a.i ? 'IS  - ' + a.i : '',
      a.fp ? 'SP  - ' + a.fp : '', a.y ? 'PY  - ' + a.y : '', a.u ? 'UR  - ' + a.u : '', ...(a.tp || []).map(t => 'KW  - ' + (topicNames().get(t) || t)), folder ? 'N1  - Folder: ' + folder : '', 'ER  - '].filter(Boolean).join('\r\n')).join('\r\n\r\n') + '\r\n';
  }
  function trailTabs(tab) {
    const tabs = [
      ['saved', 'Saved', '#/saved', store.get('cl-saved', []).length],
      ['projects', 'Projects', '#/saved?tab=projects'],
      ['read', 'Read', '#/saved?tab=read', store.get('cl-read', []).length],
      ['casebooks', 'Casebooks', '#/casebooks', window.LexCasebooks?.count()],
      ['notes', 'Notes', '#/notes'],
      ['following', 'Following', '#/following', window.LexFlags ? LexFlags.followCount() : null],
      ['recent', 'Recently viewed', '#/saved?tab=recent', recentItems().length],
      ['trail', 'Research trail', '#/saved?tab=trail', store.get(TK, []).length]
    ];
    return `<nav class="seg mylist-tabs" aria-label="My list">${tabs.map(([key, label, href, count]) =>
      `<a href="${href}"${key === tab ? ' class="on" aria-current="page"' : ''}>${label}${count == null ? '' : ` <span class="n">${count}</span>`}</a>`).join('')}</nav>`;
  }

  function viewProjects(params) {
    app().innerHTML = '<div id="rc-projects" class="fade-in">Loading projects...</div>';
    const root = $('rc-projects');
    Promise.all([window.LexCore.articlesFor(store.get('cl-saved', [])), loadScript('app-projects.js'), loadScript('app-review.js')]).then(([found]) => {
      if (root.isConnected) window.LexProjects.view(root, params, { esc, download, trailTabs, arts: () => found, toast });
    }).catch(() => {
      root.textContent = 'Could not open projects. Check your connection and browser storage, then reload.';
    });
  }

  function enhanceSaved(items) {
    const root = app(), bar = root.querySelector('.toolbar'), cards = root.querySelector('.cards');
    if (!bar || !cards) return;
    const F = folders();
    const pick = () => inFolder(items, F.of, curFolder);
    let previous = JSON.stringify(F);
    const save = () => {
      if (JSON.stringify(folders()) !== previous) {
        alert('Projects or folders changed in another tab. Reload before editing folders.');
        location.reload();
        return;
      }
      store.set(FK, F);
      previous = JSON.stringify(F);
    };
    const cardEls = [...cards.querySelectorAll('.card')];
    const idOf = c => (c.querySelector('.save-btn') || {}).dataset ? c.querySelector('.save-btn').dataset.id : '';
    let strip = $('rc-folders');
    if (!strip) { strip = document.createElement('div'); strip.id = 'rc-folders'; strip.className = 'rc-folders'; bar.parentNode.insertBefore(strip, bar); }
    const countIn = f => cardEls.filter(c => f === '*' ? true : (F.of[idOf(c)] || '') === f).length;
    function apply() {
      if (curFolder !== '*' && curFolder !== '' && !F.names.includes(curFolder)) curFolder = '*';
      for (const c of cardEls) { const f = F.of[idOf(c)] || ''; c.hidden = !(curFolder === '*' || f === curFolder); }
      const shown = cardEls.filter(c => !c.hidden).length, cnt = bar.querySelector('.count');
      bar.querySelectorAll('#exp-bb,#exp-bib,#rc-csl,#rc-ris,#rc-csv-all').forEach(b => b.disabled = !shown);
      if (cnt) cnt.innerHTML = `<b>${shown}</b> saved article${shown === 1 ? '' : 's'}${curFolder !== '*' ? ` in ${curFolder === '' ? 'Unfiled' : esc(curFolder)}` : ''}`;
      const chip = (v, label) => `<button class="rc-chip${curFolder === v ? ' on' : ''}" data-f="${esc(v)}">${esc(label)} <span class="n">${countIn(v)}</span></button>`;
      strip.innerHTML = `<div class="rc-chips" role="tablist" aria-label="Folders">${chip('*', 'All')}${F.names.map(n => chip(n, n)).join('')}${F.names.length ? chip('', 'Unfiled') : ''}<button class="rc-chip rc-new" data-new>+ New folder</button></div>`
        + (curFolder && curFolder !== '*' ? `<div class="rc-fold-tools"><button class="btn btn-ghost btn-sm" data-ren>Rename folder</button><button class="btn btn-ghost btn-sm" data-del>Delete folder</button></div>` : '');
      strip.querySelectorAll('[data-f]').forEach(b => b.onclick = () => { curFolder = b.dataset.f; apply(); });
      strip.querySelector('[data-new]').onclick = () => { const n = (prompt('Name the new folder') || '').trim(); if (!n) return; if (!F.names.includes(n)) F.names.push(n); save(); curFolder = n; fillSelects(); apply(); };
      const ren = strip.querySelector('[data-ren]'), del = strip.querySelector('[data-del]');
      if (ren) ren.onclick = () => { const n = (prompt('Rename folder', curFolder) || '').trim(); if (!n || n === curFolder) return; if (F.names.includes(n)) { toast('A folder with that name exists'); return; } F.names[F.names.indexOf(curFolder)] = n; for (const k of Object.keys(F.of)) if (F.of[k] === curFolder) F.of[k] = n;
        for (const p of F.projects || []) p.folders = p.folders.map(f => f === curFolder ? n : f);
        curFolder = n; save(); fillSelects(); apply(); };
      if (del) del.onclick = () => { if (!confirm(`Delete the folder “${curFolder}”? Its articles stay in your list, unfiled.`)) return; F.names = F.names.filter(n => n !== curFolder); for (const k of Object.keys(F.of)) if (F.of[k] === curFolder) delete F.of[k];
        for (const p of F.projects || []) p.folders = p.folders.filter(f => f !== curFolder);
        curFolder = '*'; save(); fillSelects(); apply(); };
    }
    function fillSelects() {
      for (const c of cardEls) {
        let s = c.querySelector('.rc-sel');
        if (!s) { s = document.createElement('select'); s.className = 'select rc-sel'; s.setAttribute('aria-label', 'Folder'); c.appendChild(s);
          s.onchange = () => { const id = idOf(c); let v = s.value;
            if (v === '\__new__') { v = (prompt('Name the new folder') || '').trim(); if (!v) { s.value = F.of[id] || ''; return; } if (!F.names.includes(v)) F.names.push(v); }
            if (v) F.of[id] = v; else delete F.of[id]; save(); fillSelects(); apply(); }; }
        s.innerHTML = `<option value="">Unfiled</option>${F.names.map(n => `<option value="${esc(n)}">${esc(n)}</option>`).join('')}<option value="\__new__">New folder…</option>`;
        s.value = F.of[idOf(c)] || '';
      }
    }
    fillSelects();
    // exports (respect the folder being viewed)
    const btns = bar.querySelector('div:last-child');
    if (btns && !$('rc-csv-all')) {
      const mk = (id, label) => { const b = document.createElement('button'); b.className = 'btn btn-ghost btn-sm'; b.id = id; b.textContent = label; btns.insertBefore(b, btns.firstChild); return b; };
      mk('rc-csl', 'CSL-JSON').onclick = () => downloadArticles(pick());
      mk('rc-ris', 'RIS (Zotero, EndNote)').onclick = () => download('conlaw-saved.ris', toRIS(pick()), 'application/x-research-info-systems');
      mk('rc-csv-all', 'Download CSV').onclick = () => download('conlaw-saved.csv', toCSV(pick()), 'text/csv');
    }
    apply();
    return pick;
  }

  /* ---------------------------------------------------------------- research trail */
  // first view: copy
  const TK = 'cl-trail', TOFF = 'cl-trail-off', TMAX = 150;
  // first view: end
  const KINDS = { code: 'Code section', circuit: 'Circuit case', article: 'Article', case: 'Case', author: 'Author', justice: 'Justice', statutes: 'Statute', book: 'Book', overruled: 'Overruled precedents', stats: 'Statistics', check: 'Brief checker', guide: 'Guide', corner: 'Originalist’s Corner', library: 'Library', syllabi: 'Course outline', search: 'Search', docket: 'Docket', justices: 'Justices', books: 'Books', impact: 'Rankings', topics: 'Topics', journals: 'Journals', scotus: 'Supreme Court', data: 'Data', doctrine: 'Guide', casebooks: 'Casebook' };
  // Use the trail's pause, retention and deletion policy for both views.
  // first view: copy
  function documentKey(h) {
    if (typeof h !== "string") return null;
    const path = h.split('?')[0];
    // Supreme Court IDs include both the term and docket number.
    if (/^#\/(?:case|article)\/.+/.test(path)) return path.replace(/%2f/ig, '/');
    if (/^#\/(?:book|statutes)\/[^/]+$/.test(path)) return path;
    if (/^#\/circuit\/[^/]+\/[^/]+\/[^/]+$/.test(path)) return path;
    if (/^#\/code\/materials\//.test(path)) return /^#\/code\/materials\/[^/]+\/[^/]+\/[^/]+$/.test(path) ? path : null;
    if (/^#\/code\/cfr\//.test(path)) return /^#\/code\/cfr\/[^/]+\/[^/]+$/.test(path) ? path : null;
    return path.match(/^#\/(?:library\/(?:book|statute)|code\/[^/]+)\/[^/]+/)?.[0];
  }
  function recentItems() {
    const seen = new Set();
    return store.get(TK, []).filter(x => {
      const key = documentKey(x.h);
      if (!key || seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  }
  // first view: end
  let trailTimer = 0;
  function recordTrail() {
    clearTimeout(trailTimer);
    const h = window.lcRoute(), seg = h.replace(/^#\/?/, '').split('?')[0].split('/')[0];
    if (!seg || !Object.hasOwn(KINDS, seg) || (['code', 'circuit'].includes(seg) && !documentKey(h)) || store.get(TOFF, false)) return;
    let tries = 0;
    const attempt = () => {
      if (window.lcRoute() !== h || store.get(TOFF, false)) return;
      const t = pageName();
      if (!t) { if (++tries < 8) trailTimer = setTimeout(attempt, 400); return; }
      if (seg === 'search' && !/[?&](q|topic|j)=/.test(h)) return;   // an unfiltered article list is not worth remembering
      const list = store.get(TK, []).filter(x => x.h !== h);
      list.unshift({ h, t: t.trim().replace(/\s+/g, ' ').slice(0, 140), k: seg, ts: Date.now() });
      store.set(TK, list.slice(0, TMAX));
      const el = $('trail-count'); if (el) el.textContent = Math.min(list.length, TMAX);
    };
    trailTimer = setTimeout(attempt, 500);
  }
  /* Zotero and other reference managers: Highwire `citation_*` meta tags plus a COinS span, set for article, case and book pages and removed on other routes */
  const HOME_TITLE = 'Lex Constitutio · An index of constitutional law scholarship';
  // what the page on screen is called: "17 U.S.C. § 106: Exclusive rights in copyrighted works"
  function pageName() {
    const el = document.querySelector('#app .bk-home b') || document.querySelector('#app h1');
    const t = el ? el.innerText.trim().replace(/\s*\n\s*/g, ': ').replace(/\s+/g, ' ') : '';
    return /^loading/i.test(t) ? '' : t;
  }
  /* the browser tab: a page that sets no title of its own is called by its heading. route() in app.js puts HOME_TITLE back first. */
  let lastH1 = null, lastPath = '', titleTimer = 0;
  function pageTitle() {
    clearTimeout(titleTimer);
    const h = window.lcRoute(), path = h.split('?')[0], same = path === lastPath, old = lastH1;
    lastPath = path;
    let tries = 0;
    const attempt = () => {
      if (window.lcRoute() !== h) return;
      const el = document.querySelector('#app h1'), t = pageName();
      if (!/^#?\/?$/.test(path) && document.title === HOME_TITLE) {
        if (!t || el === old && !same) { if (++tries < 30) titleTimer = setTimeout(attempt, 300); return; }   // still loading, or the last page's heading
        document.title = (t.length > 110 ? t.slice(0, 110).replace(/\s+\S*$/, '') + '…' : t) + ' · Lex Constitutio';
      }
      lastH1 = el;
    };
    titleTimer = setTimeout(attempt, 120);
  }
  // app.js tells which record an article, case or book page shows (LexCore.shown)
  function zoteroMeta() {
    document.querySelectorAll('[data-zt]').forEach(n => n.remove());
    const h = window.lcRoute(), m = /^#\/(article|case|book)\/([^?]+)/.exec(h), X = window.LexCore && window.LexCore.shown;
    if (!m || !X || X.k !== m[1]) return;
    let id = m[2];
    try { id = decodeURIComponent(id); } catch (e) { return; }   // a stray "%": no such record
    const rec = X.rec;
    if (rec.id !== id) return;
    const meta = [], ctx = ['ctx_ver=Z39.88-2004'];
    const add = (n, v) => { if (v !== undefined && v !== null && v !== '') meta.push([n, String(v)]); };
    const kev = (k, v) => { if (v !== undefined && v !== null && v !== '') ctx.push('rft.' + k + '=' + encodeURIComponent(v)); };
    const url = location.href;
    if (m[1] === 'article') {
      const j = { name: window.LexCore.journalName(rec.j) }, doi = ((rec.u || '').match(/doi\.org\/(10\.[^\s?#]+)/) || [])[1];
      add('citation_title', rec.t); (rec.a || []).forEach(n => add('citation_author', n)); add('citation_journal_title', j && j.name); add('citation_publication_date', rec.y);
      add('citation_volume', rec.v); add('citation_issue', rec.i); add('citation_firstpage', rec.fp); add('citation_doi', doi ? decodeURIComponent(doi) : ''); add('citation_pdf_url', rec.pdf || rec.oa); add('citation_language', 'en');
      ctx.push('rft_val_fmt=info:ofi/fmt:kev:mtx:journal', 'rft.genre=article'); kev('atitle', rec.t); kev('jtitle', j && j.name); kev('date', rec.y); kev('volume', rec.v); kev('issue', rec.i); kev('spage', rec.fp); (rec.a || []).forEach(n => kev('au', n)); if (doi) ctx.push('rft_id=' + encodeURIComponent('info:doi/' + decodeURIComponent(doi)));
      document.title = rec.t + ' · Lex Constitutio';
    } else if (m[1] === 'book') {
      add('citation_title', rec.title); (rec.authors || []).forEach(n => add('citation_author', n)); add('citation_publication_date', rec.year); add('citation_publisher', rec.publisher); add('citation_isbn', rec.isbn); add('citation_language', 'en');
      ctx.push('rft_val_fmt=info:ofi/fmt:kev:mtx:book', 'rft.genre=book'); kev('btitle', rec.title); kev('date', rec.year); kev('pub', rec.publisher); kev('isbn', rec.isbn); (rec.authors || []).forEach(n => kev('au', n));
      document.title = rec.title + ' · Lex Constitutio';
    } else {
      const c = /^(\d+) U\.S\. (\d+)$/.exec(window.LexCore.usCit(rec));   // Zotero has no case type in embedded metadata: a United States Reports citation imports as a reporter article
      add('citation_title', rec.n); add('citation_journal_title', c ? 'United States Reports' : ''); add('citation_volume', c && c[1]); add('citation_firstpage', c && c[2]); add('citation_publication_date', rec.dec || rec.y);
      add('citation_publisher', 'Supreme Court of the United States'); add('DC.type', 'Legal Case'); add('DC.identifier', rec.d ? 'No. ' + rec.d : ''); add('citation_pdf_url', rec.pdf); add('citation_language', 'en');
      ctx.push('rft_val_fmt=info:ofi/fmt:kev:mtx:journal', 'rft.genre=article'); kev('atitle', rec.n); kev('jtitle', c ? 'United States Reports' : ''); kev('date', rec.dec || rec.y); kev('volume', c && c[1]); kev('spage', c && c[2]);
      document.title = rec.n + ' · Lex Constitutio';
    }
    add('citation_abstract_html_url', url);
    for (const [n, v] of meta) { const el = document.createElement('meta'); el.setAttribute(n.startsWith('DC.') ? 'name' : 'name', n); el.content = v; el.setAttribute('data-zt', ''); document.head.appendChild(el); }
    const sp = document.createElement('span'); sp.className = 'Z3988'; sp.setAttribute('data-zt', ''); sp.title = ctx.join('&'); sp.hidden = true; document.body.appendChild(sp);
  }
  window.addEventListener('lc:shown', zoteroMeta);
  function viewTrail(recent = false) {
    const list = recent ? recentItems() : store.get(TK, []), off = store.get(TOFF, false);
    const day = ts => { const d = new Date(ts), t = new Date(); const s = x => x.toDateString(); return s(d) === s(t) ? 'Today' : s(d) === s(new Date(t - 864e5)) ? 'Yesterday' : d.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' }); };
    let last = '';
    app().innerHTML = `<div class="fade-in"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><span>My list</span></div>
      <h1>My list</h1><p>${recent ? 'Recently viewed documents from your research trail. Removing a document also removes its visits from the trail.' : 'Your research trail shows the pages you opened recently, newest first.'} Stored in this browser only.</p>${trailTabs(recent ? 'recent' : 'trail')}</div>
      <div class="layout" style="grid-template-columns:1fr"><div>
        <div class="toolbar"><div class="count"><b>${list.length}</b> ${recent ? 'document' : 'page'}${list.length === 1 ? '' : 's'}</div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center"><label class="rc-off"><input type="checkbox" id="trail-off"${off ? ' checked' : ''}> Pause recording</label><button class="btn btn-ghost btn-sm" id="trail-clear"${list.length ? '' : ' disabled'}>${recent ? 'Clear recently viewed' : 'Clear history'}</button></div></div>
        ${list.length ? `<ul class="rc-trail">${list.map((x, i) => { const g = day(x.ts), head = g !== last ? `<li class="rc-day">${esc(g)}</li>` : ''; last = g;
          return head + `<li><a href="${esc(x.h)}">${esc(x.t)}</a><span class="m">${esc(x.h.startsWith("#/code/cfr/") ? "Regulation" : x.h.startsWith("#/code/materials/") ? (/\/ag\//.test(x.h) ? "AG opinion" : "Court rule") : x.h.startsWith("#/library/book/") ? "Book" : x.h.startsWith("#/library/statute/") ? "Statute" : KINDS[x.k] || "")} · ${new Date(x.ts).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })}</span><button class="linkish" data-remove-visit="${i}" aria-label="Remove ${esc(x.t)}">Remove</button></li>`; }).join('')}</ul>`
        : `<div class="empty"><h3>${recent ? 'No recently viewed documents' : 'Nothing in your trail yet'}</h3><p>${off ? 'Recording is paused.' : recent ? 'Open a case, article, code section or book to see it here.' : 'Articles, cases, authors and other pages you open will appear here.'}</p></div>`}
      </div></div></div>`;
    function removeVisits(items) {
      const keys = new Set(items.map(x => recent ? documentKey(x.h) : x.h));
      const keep = store.get(TK, []).filter(x => !keys.has(recent ? documentKey(x.h) : x.h));
      store.set(TK, keep);
      viewTrail(recent);
      const el = $('trail-count'); if (el) el.textContent = keep.length;
    }
    app().querySelectorAll('[data-remove-visit]').forEach(b => {
      b.onclick = () => removeVisits([list[b.dataset.removeVisit]]);
    });
    $('trail-clear').onclick = () => {
      if (confirm(recent ? 'Remove all recently viewed documents from your research trail?' : 'Clear your research trail?')) removeVisits(list);
    };
    $('trail-off').onchange = e => { store.set(TOFF, e.target.checked); toast(e.target.checked ? 'Trail recording paused' : 'Trail recording on'); };
  }

  /* ---------------------------------------------------------------- feed links on list pages */
  function decorateFeeds() {
    const h = window.lcRoute().replace(/^#\/?/, ''), seg = h.split('?')[0].split('/')[0];
    const head = document.querySelector('#app .page-head') || (seg === 'author' ? document.querySelector('#app .article h1') : null);   // author pages have no page-head
    if (!head || document.querySelector('#app .rc-feedlink')) return;
    let f = null, label = '';
    const q = new URLSearchParams(h.split('?')[1] || '');
    if (seg === 'topics') { f = 'new-articles'; label = 'new articles'; }
    else if (seg === 'search') { const t = q.get('topic'); f = t ? 'topic-' + t : 'new-articles'; label = t ? 'this topic' : 'new articles'; }
    else if (seg === 'scotus' && !q.get('q')) { f = 'decided-cases'; label = 'newly decided cases'; }
    else if (seg === 'overruled') { f = 'overruled'; label = 'new overrulings'; }
    else if (seg === 'author' && h.split('?')[0].split('/')[1]) {
      let who = h.split('?')[0].split('/')[1];
      try { who = decodeURIComponent(who); } catch (e) { /* a stray "%": keep it as typed */ }
      f = 'author-' + who.replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, ''); label = 'new articles by this author';
    }
    if (!f) return;
    loadGlobal('feeds', 'FEEDS').then(F => {
      if (!F || !F.feeds.some(x => x.id === f) || document.querySelector('#app .rc-feedlink')) return;
      const p = document.createElement('p'); p.className = 'rc-feedlink';
      const furl = 'https://lexconstitutio.com/feeds/' + f + '.xml', eu = encodeURIComponent(furl);
      p.innerHTML = `<a href="feeds/${esc(f)}.xml" class="rc-feedtoggle" aria-expanded="false" title="How to follow this feed in a feed reader">Follow ${esc(label)} by feed</a> · <a href="#/data">Data &amp; feeds</a>
        <span class="rc-feedbox" style="display:none;margin:8px 0;padding:10px 12px;border:1px solid var(--line,#ccc);border-radius:3px;font-size:13px;line-height:1.5;max-width:560px">
          <b>What is a feed?</b> A feed lets a feed reader tell you when something new appears here, with no account or email. Paste this address into your reader:
          <span style="display:flex;gap:6px;margin:6px 0"><input class="rc-feedurl" readonly value="${esc(furl)}" style="flex:1;min-width:0;font-size:12.5px;padding:4px 6px"><button type="button" class="btn btn-ghost btn-sm rc-feedcopy">Copy</button></span>
          Or open it in <a href="https://feedly.com/i/subscription/feed/${eu}" target="_blank" rel="noopener">Feedly</a> · <a href="https://www.inoreader.com/?add_feed=${eu}" target="_blank" rel="noopener">Inoreader</a> · <a href="https://www.newsblur.com/?url=${eu}" target="_blank" rel="noopener">NewsBlur</a>.
          <span style="display:block;color:var(--ink-3)">The address itself is a plain data file meant for readers (<a href="feeds/${esc(f)}.xml" target="_blank" rel="noopener">view the raw file</a>).</span>
        </span>`;
      const tg = p.querySelector('.rc-feedtoggle'), bx = p.querySelector('.rc-feedbox');
      tg.addEventListener('click', e => { e.preventDefault(); const o = bx.style.display === 'none'; bx.style.display = o ? 'block' : 'none'; tg.setAttribute('aria-expanded', String(o)); });
      p.querySelector('.rc-feedcopy').addEventListener('click', e => { const u = p.querySelector('.rc-feedurl'); u.select(); (navigator.clipboard ? navigator.clipboard.writeText(furl) : Promise.reject()).then(() => { e.target.textContent = 'Copied'; }, () => document.execCommand('copy')); });
      if (head.tagName === 'H1') head.insertAdjacentElement('afterend', p); else head.appendChild(p);
    }).catch(() => {});
  }
  window.addEventListener('hashchange', () => { recordTrail(); zoteroMeta(); pageTitle(); setTimeout(decorateFeeds, 700); });
  window.addEventListener('load', () => { recordTrail(); zoteroMeta(); pageTitle(); setTimeout(decorateFeeds, 900); const el = $('trail-count'); if (el) el.textContent = store.get(TK, []).length; });

  /* ---------------------------------------------------------------- related articles */
  // Scores every other article by: Supreme Court cases both cite (rarer cases count more), shared topics, shared keywords,
  // direct citation either way, and later articles that cite both (read from the footnote index). All computed from the
  // site's own data in the browser; no outside calls.
  const decadeOf = a => Math.floor((a.y || 0) / 10) * 10;
  let XLmap = null;
  function loadXL() {
    if (XLmap) return Promise.resolve(XLmap);
    return loadGlobal('xl-index', 'XL_INDEX').then(ix => Promise.all((ix.art || []).map(j => loadScript('data/xl/art/' + j + '.js').catch(() => {})))).then(() => {
      const caseOf = new Map(), df = new Map();
      for (const [id, r] of Object.entries(window.XL_ART || {})) {
        const cs = (r.c || []).map(x => x[0]); caseOf.set(id, new Set(cs));
        for (const c of cs) df.set(c, (df.get(c) || 0) + 1);
      }
      return (XLmap = { caseOf, df });
    });
  }
  const ftDecade = d => loadGlobal('ft-index', 'FT_INDEX').then(ix => (ix.art || []).includes(String(d)) ? loadScript('data/ft/art-' + d + '.js').catch(() => {}) : null).then(() => window.FT_ART || {});
  function relatedArticles(a, el) {
    if (!el) return;
    const A = arts(), J = journals(), T = topicNames();
    const kw = new Set((a.kw || []).map(k => k.toLowerCase())), tp = new Set(a.tp || []);
    const cand = new Map();   // id -> {s, why:Set}
    const bump = (id, s, why) => { if (id === a.id || !A.has(id)) return; const c = cand.get(id) || { s: 0, why: {} }; c.s += s; c.why[why] = (c.why[why] || 0) + 1; cand.set(id, c); };
    for (const b of A.values()) {
      if (b === a) continue;
      let s = 0, n = 0;
      for (const t of b.tp || []) if (tp.has(t)) { s += 2; n++; }
      for (const k of b.kw || []) if (kw.has(k.toLowerCase())) { s += 1; n++; }
      if (s >= 4) bump(b.id, s, 'topic');
    }
    const draw = (stage) => {
      const list = [...cand].map(([id, c]) => [A.get(id), c]).sort((x, y) => y[1].s - x[1].s || (y[0].c || 0) - (x[0].c || 0)).slice(0, 6);
      if (!list.length) return;
      const reason = c => [c.why.case ? `cites ${c.why.case} of the same Supreme Court case${c.why.case === 1 ? '' : 's'}` : '', c.why.cites ? 'cites or is cited by this article' : '', c.why.citer ? `${c.why.citer} later article${c.why.citer === 1 ? '' : 's'} cite both` : '', c.why.topic ? 'shared topics' : ''].filter(Boolean).join(' · ');
      el.innerHTML = `<h2>Related articles</h2><ul class="mini-list rc-rel">${list.map(([b, c]) => `<li><a class="t" href="#/article/${encodeURIComponent(b.id)}">${esc(b.t)}</a><div class="m">${esc((b.a || []).slice(0, 2).join(', ') || 'Author not listed')} · ${esc(J.get(b.j) || '')}${b.y ? ' · ' + b.y : ''}${b.c != null && !b.rv && !b.cx ? ' · ' + fmt(b.c) + ' citations' : ''}</div><div class="m rc-why">${esc(reason(c))}</div></li>`).join('')}</ul>
        <p class="muted-line" style="font-size:12.5px">Matched from the articles’ footnotes, shared cases, topics and keywords in this index${stage < 2 ? '…' : '.'}</p>`;
    };
    draw(0);
    const tok = window.lcRoute();
    loadXL().then(X => {
      if (window.lcRoute() !== tok) return;
      const mine = X.caseOf.get(a.id);
      if (mine && mine.size) {
        const shared = new Map();
        for (const [id, cs] of X.caseOf) { if (id === a.id) continue; let s = 0, n = 0; for (const c of cs) if (mine.has(c)) { s += 1 / Math.log(2 + (X.df.get(c) || 1)); n++; } if (n) shared.set(id, [s, n]); }
        for (const [id, [s, n]] of shared) { bump(id, Math.min(8, s * 3), 'case'); cand.get(id).why.case = n; }
      }
      draw(1);
      return ftDecade(decadeOf(a)).then(F => {
        if (window.lcRoute() !== tok) return;
        const r = F[a.id]; if (!r) return;
        const mineCited = new Set((r.a || []).map(x => x[0])), mineBy = new Set(r.b || []);
        for (const id of mineCited) bump(id, 5, 'cites');
        for (const id of mineBy) bump(id, 5, 'cites');
        // shared citers: articles whose "cited by" list overlaps this one's (bibliographic coupling on the citing side)
        const top = [...cand].sort((x, y) => y[1].s - x[1].s).slice(0, 40).map(x => A.get(x[0]));
        const decs = [...new Set(top.map(decadeOf))].slice(0, 3);
        return Promise.all(decs.map(ftDecade)).then(() => {
          if (window.lcRoute() !== tok) return;
          const FT = window.FT_ART || {};
          if (mineBy.size) for (const b of top) { const rb = FT[b.id]; if (!rb) continue; let n = 0; for (const x of rb.b || []) if (mineBy.has(x)) n++; if (n) { bump(b.id, Math.min(6, n * 2), 'citer'); cand.get(b.id).why.citer = n; } }
        });
      });
    }).catch(() => {}).then(() => draw(2));
  }

  /* "Also consider": Supreme Court cases that a set of cases cite, are cited together with, or are cited by, ranked by how
     many of the set point to each (the precedents graph, data/precedents/<year>.js). Used by the brief checker and by
     article pages (the cases an article's footnotes cite). */
  function alsoInto(el, ids, I, OV, PI, stale, words) {
    const have = new Set(ids), found = ids.map(id => I.byId.get(id)).filter(Boolean);
    const years = [...new Set(found.map(e => String(e[3])))].filter(y => PI.includes(y));
    if (!found.length || !years.length) return;
    el.innerHTML = '<p class="muted-line">Looking for related authorities…</p>';
    Promise.all(years.map(y => loadScript('data/precedents/' + y + '.js').catch(() => {}))).then(() => {
      if (stale()) return;
      const P = window.PRECEDENTS || {}, score = new Map(), W = { c: 2, r: 1.5, b: 1 };
      for (const e of found) {
        const rec = P[e[0]]; if (!rec) continue;
        for (const k of ['c', 'r', 'b']) for (const id of rec[k] || []) {
          if (have.has(id) || !I.byId.has(id)) continue;
          const sc = score.get(id) || { n: 0, w: 0, k: { c: 0, r: 0, b: 0 } };
          sc.n++; sc.w += W[k]; sc.k[k]++; score.set(id, sc);
        }
      }
      const minN = found.length >= 4 ? 2 : 1;
      const list = [...score].filter(([, x]) => x.n >= minN).sort((a, b) => b[1].w - a[1].w || (I.byId.get(b[0])[5] - I.byId.get(a[0])[5])).slice(0, words.max || 12);
      if (!list.length) { el.innerHTML = ''; return; }
      el.innerHTML = `<h2 class="${words.hClass || 'rc-h'}">Also consider</h2><p class="muted-line">${esc(words.intro)}</p>
        <ul class="mini-list">${list.map(([id, x]) => { const e = I.byId.get(id), st = statusOf(id, e[2], OV, citatorLoaded());
          const parts = [x.k.c ? `cited by ${x.k.c} of ${words.who}` : '', x.k.r ? `closely related to ${x.k.r}` : '', x.k.b ? `cites ${x.k.b} of them` : ''].filter(Boolean);
          return `<li><a class="t" href="${caseHref(id)}">${esc(e[1])}</a><div class="m">${esc(e[2] || '')}${e[2] ? ' · ' : ''}${esc(e[3])} · ${esc(parts.join('; '))}</div>${st.over.length ? `<div class="m">${badge(st)}</div>` : ''}</li>`; }).join('')}</ul>
        <p class="attrib" style="font-size:12.5px">From the citation graph of the Caselaw Access Project (Harvard Law School Library) and CourtListener, as on each case page’s Precedents panel.</p>`;
    });
  }
  // article pages: cases often cited with the ones this article's footnotes cite, that it does not cite itself
  function alsoForArticle(el, caseIds) {
    if (!el || !caseIds.length) return;
    const route = window.lcRoute();
    Promise.all([loadGlobal('caseindex', 'CASE_INDEX'), loadGlobal('overruled', 'OVERRULED'), loadGlobal('precedents-index', 'PRECEDENTS_INDEX').catch(() => [])]).then(([ix, O, PI]) => {
      if (window.lcRoute() !== route) return;
      alsoInto(el, caseIds, caseIndex(ix), ovIndex(O), PI || [], () => window.lcRoute() !== route || !document.body.contains(el),
        { who: 'the cases it cites', hClass: '', max: 10, intro: 'Supreme Court cases that the cases this article cites also cite, are cited with, or are cited by, and that the article itself does not cite. Leads for further reading, not omissions.' });
    }).catch(() => {});
  }
  /* ---------------------------------------------------------------- incorporation chart (#/incorporation) */
  // which Bill of Rights guarantees apply to the states, when and by which case (data/incorporation.js, scripts/build_incorporation.py)
  const ORDN = { 1: 'First', 2: 'Second', 3: 'Third', 4: 'Fourth', 5: 'Fifth', 6: 'Sixth', 7: 'Seventh', 8: 'Eighth' };
  const INC_ST = { yes: ['inc-yes', 'Applies to the states'], no: ['inc-no', 'Held not to apply'], assumed: ['inc-as', 'Assumed to apply'], open: ['inc-open', 'Never decided'] };
  function viewIncorp(params) {
    const el = app();
    el.innerHTML = '<p class="muted-line" style="padding:40px 0">Loading…</p>';
    loadGlobal('incorporation', 'INCORPORATION').then(D => {
      const view = params && params.get('v') === 'time' ? 'time' : 'amd';
      const rows = D.rows, nYes = rows.filter(r => r.s === 'yes').length;
      const caseLink = r => r.id ? `<a href="${caseHref(r.id)}"><i>${esc(r.n)}</i></a>, ${esc(r.c)} (${r.y})` : '';
      const badgeOf = r => `<span class="inc-st ${INC_ST[r.s][0]}">${INC_ST[r.s][1]}</span>`;
      const row = r => `<tr><td data-l="Guarantee"><div>${esc(r.g)}${view === 'time' ? ` <span class="muted">(${ORDN[r.a]} Amendment)</span>` : ''}</div></td><td data-l="Status">${badgeOf(r)}</td><td data-l="Case"><div>${caseLink(r) || '<span class="muted">—</span>'}${r.note ? `<div class="inc-note">${esc(r.note)}</div>` : ''}</div></td></tr>`;
      const head = '<thead><tr><th>Guarantee</th><th>Status</th><th>Case</th></tr></thead>';
      let body;
      if (view === 'time') {
        const t = rows.filter(r => r.y).sort((a, b) => a.y - b.y);
        body = `<div class="st-scroll"><table class="st-table ov-table inc-table">${head}<tbody>${t.map(row).join('')}</tbody></table></div>`;
      } else {
        const amds = [...new Set(rows.map(r => r.a))];
        body = amds.map(a => `<h2 class="inc-h">${ORDN[a]} Amendment</h2><div class="st-scroll"><table class="st-table ov-table inc-table">${head}<tbody>${rows.filter(r => r.a === a).map(row).join('')}</tbody></table></div>`).join('');
      }
      el.innerHTML = `<div class="fade-in">
        <div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/corner">Originalist's Corner</a><span>/</span><a href="#/corner/constitution">The Annotated Constitution</a><span>/</span><span>Incorporation</span></div>
          <h1>Which rights apply to the states?</h1>
          <p>The Bill of Rights first bound only the federal government. Through the Fourteenth Amendment the Supreme Court has applied most of its guarantees to the states, one case at a time. See which guarantees apply, when they began to, and the case that decided it: ${nYes} of ${rows.length} listed here apply today.</p>
          ${window.LexCore?.cornerTabs ? LexCore.cornerTabs('incorp') : ''}
          <div class="seg" role="group" aria-label="Order" style="margin-top:14px"><a href="#/incorporation" class="${view === 'amd' ? 'on' : ''}">By amendment</a><a href="#/incorporation?v=time" class="${view === 'time' ? 'on' : ''}">By year</a></div>
        </div>
        <div class="layout" style="grid-template-columns:1fr"><div class="inc-body">${body}
          <p class="attrib">Sources: ${esc(D.src)}. The Ninth and Tenth Amendments are left out: they reserve rights and powers rather than guarantee them against government.${D.u ? ` Last updated ${esc(D.u)}.` : ''}</p>
        </div></div></div>`;
    }).catch(() => { el.innerHTML = '<div class="empty"><h3>The chart could not be loaded</h3></div>'; });
  }
  window.LexResearch = { downloadArticles, caseFile, _test: { articleCSL, inFolder }, viewIncorp, alsoForArticle, viewCheck, viewData, viewTrail, viewProjects, enhanceSaved, relatedArticles, trailTabs, recentItems, extract: text => extract(text, caseIndex(window.CASE_INDEX)) };
})();
