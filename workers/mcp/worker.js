/* Lex Constitutio MCP server (Cloudflare Worker "lex-mcp"), read-only.

   Lets AI apps (Claude, ChatGPT, coding tools and other MCP clients) look things up on the site through the Model Context
   Protocol: https://lexconstitutio.com/mcp, Streamable HTTP transport, stateless, JSON responses (no SSE stream).
   Every answer comes from the site's own public data files, fetched from the site like any reader would and cached at
   Cloudflare; nothing is written anywhere.

   Data it reads (all under /data/ on the site):
     mcp/terms/<hh>.json, mcp/rows/<k>.json, mcp/years.json   case search (scripts/build_mcp_data.py)
     mcp/constitution.json                the Constitution's text by clause (scripts/build_mcp_data.py)
     case/<xx>.js                         a case's name, citation, dates, summary, holding, links (build_case_shards.py)
     citator/<year>.js, citator-flags.js, overruled.js   later citing decisions and treatment (build_citator.py etc.)
     case-doctrines/<x>.js, doctrines-index.js, doctrine-lists/<id>.js   doctrine pages and their cases
     ft/case-<year>.js, seo/a/<xx>.json   scholarship that cites a case: title and citation only, with a link
   Law review articles are only ever named and linked (title, citation, address), never quoted: many are in copyright.
   Doctrine "sides" (camps) are left out while they are drafts.

   Limits: 60 requests a minute per IP address (Workers rate limiting binding LIMITER, see wrangler.toml; an in-memory
   fallback per isolate when the binding is missing), request bodies up to 64 KB, batches up to 10 calls, lists up to 20
   rows. The free plan allows 10 ms of CPU a request, so the Worker reads only small files and keeps them per isolate.
   Deploy: see workers/mcp/README.md. */

const SITE = 'https://lexconstitutio.com';
const SERVER = { name: 'lex-constitutio', title: 'Lex Constitutio', version: '0.1.0' };
const VERSIONS = ['2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05'];
const TTL = 3600;              // seconds Cloudflare keeps a data file
const MAX_BODY = 64 * 1024;
const MAX_BATCH = 10;
const RATE = { limit: 60, period: 60 };
const INSTRUCTIONS = 'Lex Constitutio is a free research site on U.S. constitutional law. These tools search its Supreme Court '
  + 'cases (1791 to now), show a case\'s summary and holding, its citator status (whether later decisions overruled, limited or '
  + 'questioned it) and the later decisions citing it, its doctrine pages, scholarship citing a case (titles and links only) and '
  + 'the Constitution\'s text. Case ids look like "1940-1955/347us483" or "2025/24-621"; get them from search_cases. Citator '
  + 'flags other than "Overruled" and "Overruled in part" are computed from the opinions\' words and can be wrong: say so, and '
  + 'link the case page so the reader can check.';

/* ------------------------------------------------------------------ data */
let ENV = {};                    // the Worker's env (DATA_ORIGIN, LIMITER); the same object for every request
const memo = new Map();          // path -> Promise of parsed data, per isolate
const MEMO_MAX = 80;

function parseScript(s) {
  // window.X={...};  |  window.X=window.X||{};Object.assign(window.X,{...});  |  window.X=Object.assign(window.X||{},{...});
  const a = s.indexOf('Object.assign(');
  if (a >= 0) {
    const c = s.indexOf(',', a + 14);
    const b = s.indexOf('{', c);
    return JSON.parse(s.slice(b, s.lastIndexOf(')')));
  }
  const e = s.indexOf('=');
  return JSON.parse(s.slice(e + 1).trim().replace(/;\s*$/, ''));
}

function load(env, path) {
  if (memo.has(path)) {
    const p = memo.get(path);
    memo.delete(path); memo.set(path, p);   // most recent last
    return p;
  }
  const base = (env && env.DATA_ORIGIN) || SITE;
  const p = fetch(`${base}/data/${path}`, { cf: { cacheTtl: TTL, cacheEverything: true } }).then(r => {
    if (r.status === 404) return null;
    if (!r.ok) throw new Error(`data ${path}: ${r.status}`);
    return r.text().then(t => path.endsWith('.json') ? JSON.parse(t) : parseScript(t));
  });
  p.catch(() => memo.delete(path));
  memo.set(path, p);
  while (memo.size > MEMO_MAX) memo.delete(memo.keys().next().value);
  return p;
}

function hash(s) {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return h;
}
const fnv = id => (hash(id) % 256).toString(16).padStart(2, '0');   // the site's 256 small files per kind
const MAX_FLAG_IDS = 40;   // each id can need its own small file, and a Worker may read 50 files per request on the free plan
const BUCKETS = 128, CHUNK = 250;                                   // as scripts/build_mcp_data.py
const termFile = t => (hash(t) % BUCKETS).toString(16).padStart(2, '0');
const caseFile = id => load(ENV, `case/${fnv(id)}.js`).then(D => (D && Object.hasOwn(D, id) ? D[id] : null));

/* ------------------------------------------------------------------ helpers */
class UserError extends Error {}
const CASE_ID = /^[\w.-]+(?:\/[\w.-]+){0,2}$/;
const DOC_ID = /^[a-z0-9-]{1,80}$/;
const caseUrl = id => `${SITE}/case/${id}/`;
const articleUrl = id => `${SITE}/article/${id}/`;
const doctrineUrl = id => `${SITE}/doctrines/${id}/`;
const clip = (s, n) => (s && s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + ' …' : s || '');
const int = (v, d, lo, hi) => { const n = Number.isFinite(+v) && v !== '' && v != null ? Math.trunc(+v) : d; return Math.min(hi, Math.max(lo, n)); };

function fold(s) {
  return String(s).normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[‘’]/g, "'");
}
// the same words scripts/build_mcp_data.py indexes
const STOP = new Set(['v', 'vs', 'of', 'the', 'and', 'a', 'an', 'in', 'on', 'for', 'to', 'at', 'by', 'et', 'al', 'al.', 'co', 'inc', 'u', 's']);
function words(s) {
  const out = [];
  for (const m of fold(s).matchAll(/[a-z0-9][a-z0-9'.&-]*/g)) {
    const w = m[0].replace(/^[.'\-&]+|[.'\-&]+$/g, '').replace(/'s/g, '').replace(/'/g, '');
    if (w.length >= 2 && !STOP.has(w)) out.push(w);
  }
  return out;
}

function caseId(v) {
  const id = String(v || '').trim().replace(/^https?:\/\/[^/]+\/(?:#\/)?case\//, '').replace(/\/+$/, '');
  if (!CASE_ID.test(id) || id.split('/').some(p => p === '.' || p === '..')) throw new UserError('case_id must be a case id from search_cases, e.g. "1940-1955/347us483".');
  return id;
}

async function caseRow(id) {
  const c = await caseFile(id);
  return c ? { id, name: c.n, citation: c.cit || null, decided: c.dec || null, year: c.y || null, url: caseUrl(id) } : { id, name: null, url: caseUrl(id) };
}
const rowsFor = ids => Promise.all(ids.map(caseRow));

/* --------------------------------------------------------------- citator */
const FLAGS = {
  r: 'Overruled (verified list)', p: 'Overruled in part (verified list)', d: 'Repudiated or abandoned, not expressly overruled (verified list)',
  o: 'Possibly limited or overruled (computed from a later majority opinion\'s words)', y: 'Questioned (computed from a later majority opinion\'s words)',
  a: 'Relies on a precedent the Court later overruled (computed)'
};
const FLAG_ORDER = ['r', 'p', 'd', 'o', 'y', 'a'];
const TREAT = { o: 'Overruling language', l: 'Limited or superseded', q: 'Questioned', d: 'Distinguished', f: 'Followed or reaffirmed', c: 'Cited' };

async function flagOf(id) {
  const F = await load(ENV, 'citator-flags.js');
  if (!F) throw new Error('citator flags missing');   // never answer "no flag" when the list could not be read
  for (const k of FLAG_ORDER) if (F && (F[k] || []).includes(id)) return { code: k, label: FLAGS[k] };
  return null;
}

async function citatorRecord(id, year) {
  const ix = await load(ENV, 'citator-index.js');
  if (!ix) throw new Error('citator index missing');
  for (const y of year ? [year, year - 1, year + 1] : []) {
    if (!ix.includes(String(y))) continue;
    const C = await load(ENV, `citator/${y}.js`);
    if (!C) throw new Error('citator year file missing');
    if (Object.hasOwn(C, id)) return { ...C[id], shardYear: y };
  }
  return null;
}

async function overruledInfo(id) {
  const O = await load(ENV, 'overruled.js');
  if (!O) return {};
  const ref = c => ({ id: c[0] || null, name: c[1], citation: c[2] || null, year: c[3] || null, url: c[0] ? caseUrl(c[0]) : null });
  const by = (O.pairs || []).filter(p => p.o && p.o[0] === id).map(p => ({ ...ref(p.g), in_part: !!p.p }));
  const overrules = (O.pairs || []).filter(p => p.g && p.g[0] === id).map(p => ({ ...ref(p.o), in_part: !!p.p }));
  const rep = (O.rep || []).filter(r => r.c && r.c[0] === id).map(r => ({ kind: r.k, quote: r.q || null, by: (r.by || []).map(ref) }));
  return { overruled_by: by, overrules, repudiated: rep };
}

/* ----------------------------------------------------------------- tools */
const RO = { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false };
const TOOLS = [
  {
    name: 'search_cases',
    title: 'Search Supreme Court cases',
    description: 'Find U.S. Supreme Court decisions on Lex Constitutio by case name words, U.S. Reports citation (e.g. "347 U.S. 483") or docket number (e.g. "24-621"). Results come most cited first. Returns case ids for the other tools.',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', description: 'Words from the case name, a U.S. Reports citation or a docket number.', maxLength: 200 },
        from_year: { type: 'integer', description: 'Earliest decision year.' },
        to_year: { type: 'integer', description: 'Latest decision year.' },
        limit: { type: 'integer', description: 'How many results (1 to 20, default 10).', minimum: 1, maximum: 20 }
      },
      required: ['query'], additionalProperties: false
    },
    annotations: { title: 'Search Supreme Court cases', ...RO },
    run: searchCases
  },
  {
    name: 'get_case',
    title: 'Get a Supreme Court case',
    description: 'A Supreme Court decision\'s record on Lex Constitutio: name, citation, dates, docket, the question, summary and holding, citator status (overruled, limited, questioned), what overruled it or what it overruled, how many later decisions cite it, the doctrine pages that list it, and links to the opinion.',
    inputSchema: { type: 'object', properties: { case_id: { type: 'string', description: 'Case id from search_cases, e.g. "1940-1955/347us483".' } }, required: ['case_id'], additionalProperties: false },
    annotations: { title: 'Get a Supreme Court case', ...RO },
    run: getCase
  },
  {
    name: 'get_citing_decisions',
    title: 'Later decisions citing a case',
    description: 'Later Supreme Court decisions that cite a case (the site\'s citator), with how each treated it (overruling language, limited, questioned, distinguished, followed, cited), opinion types citing it, discussion depth and available excerpts. The list may be truncated. Negative treatment is computed from the opinions\' words and confirmed by a model; it can be wrong.',
    inputSchema: {
      type: 'object',
      properties: {
        case_id: { type: 'string', description: 'Case id from search_cases.' },
        opinion: { type: 'string', enum: ['any', 'court', 'concurrence', 'dissent', 'separate_only', 'unknown'], description: 'Which opinions cite the case. Court includes pluralities. A mixed concurrence and dissent matches both filters.' },
        treatment: { type: 'string', enum: ['any', 'negative', 'overruling', 'limited', 'questioned', 'distinguished', 'followed', 'cited'], description: 'Only this treatment (default any). "negative" is overruling, limited or questioned.' },
        sort: { type: 'string', enum: ['depth', 'newest', 'oldest'], description: 'depth (default): the decisions that discuss it most first.' },
        limit: { type: 'integer', minimum: 1, maximum: 20, description: 'How many (1 to 20, default 10).' }
      },
      required: ['case_id'], additionalProperties: false
    },
    annotations: { title: 'Later decisions citing a case', ...RO },
    run: citingDecisions
  },
  {
    name: 'check_citator_flags',
    title: 'Check citator flags for several cases',
    description: 'For up to 40 case ids, whether each has a citator flag (overruled, overruled in part, repudiated, possibly limited, questioned, or relies on overruled precedent). A case found with no flag has no known negative treatment on the site; an id that is not on the site is marked found: false.',
    inputSchema: { type: 'object', properties: { case_ids: { type: 'array', items: { type: 'string' }, minItems: 1, maxItems: MAX_FLAG_IDS } }, required: ['case_ids'], additionalProperties: false },
    annotations: { title: 'Check citator flags', ...RO },
    run: checkFlags
  },
  {
    name: 'list_doctrines',
    title: 'List doctrine pages',
    description: 'The site\'s constitutional doctrine pages (e.g. "Judicial review & supremacy", "Abortion"), with ids, groups and short descriptions. Optionally filter by words or group.',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', maxLength: 200, description: 'Words to match in the name or description.' },
        group: { type: 'string', description: 'Group id: foundations, judicial, federalism, executive, liberty, expression, criminal or democracy.' }
      },
      additionalProperties: false
    },
    annotations: { title: 'List doctrine pages', ...RO },
    run: listDoctrines
  },
  {
    name: 'get_doctrine',
    title: 'Get a doctrine page',
    description: 'A doctrine page: its description, its leading and other Supreme Court cases (leading cases first), and related law review articles (titles, citations and links only).',
    inputSchema: {
      type: 'object',
      properties: {
        doctrine_id: { type: 'string', description: 'Doctrine id from list_doctrines, e.g. "judicial-review".' },
        limit: { type: 'integer', minimum: 1, maximum: 20, description: 'How many cases (1 to 20, default 10).' },
        articles: { type: 'integer', minimum: 0, maximum: 8, description: 'How many related articles (0 to 8, default 3).' }
      },
      required: ['doctrine_id'], additionalProperties: false
    },
    annotations: { title: 'Get a doctrine page', ...RO },
    run: getDoctrine
  },
  {
    name: 'find_scholarship_on_case',
    title: 'Scholarship citing a case',
    description: 'Law review articles on Lex Constitutio that cite a Supreme Court case, most citations first. Titles, citations and links only; the articles themselves are on the journals\' sites.',
    inputSchema: {
      type: 'object',
      properties: { case_id: { type: 'string', description: 'Case id from search_cases.' }, limit: { type: 'integer', minimum: 1, maximum: 10, description: 'How many (1 to 10, default 5).' } },
      required: ['case_id'], additionalProperties: false
    },
    annotations: { title: 'Scholarship citing a case', ...RO },
    run: scholarship
  },
  {
    name: 'get_constitution_text',
    title: 'Constitution text',
    description: 'The text of the U.S. Constitution by clause (National Archives). Give a clause id (e.g. "a1s8c3", "am14s1"), a label such as "Article I, Section 8, Clause 3" or "Fourteenth Amendment", or words to find.',
    inputSchema: { type: 'object', properties: { query: { type: 'string', maxLength: 200, description: 'Clause id, label or words.' } }, required: ['query'], additionalProperties: false },
    annotations: { title: 'Constitution text', ...RO },
    run: constitution
  }
];

async function searchCases(a) {
  const q = String(a.query || '').trim();
  if (!q) throw new UserError('query is empty.');
  const limit = int(a.limit, 10, 1, 20);
  const lo = a.from_year != null ? int(a.from_year, 0, 0, 3000) : 0, hi = a.to_year != null ? int(a.to_year, 3000, 0, 3000) : 3000;
  const terms = new Set();
  let rest = q;
  for (const m of q.matchAll(/(\d+)\s*U\.?\s*S\.?\s*(\d+)/gi)) { terms.add(`${m[1]}us${m[2]}`); rest = rest.replace(m[0], ' '); }
  for (const m of rest.matchAll(/\b(\d{1,2}-\d{1,5})\b/g)) { terms.add(m[1]); rest = rest.replace(m[0], ' '); }
  for (const w of words(rest)) terms.add(w);
  const list = [...terms].slice(0, 6);
  if (!list.length) throw new UserError('Give at least one word of the case name, a citation like "347 U.S. 483" or a docket number.');
  const shards = await Promise.all(list.map(t => load(ENV, `mcp/terms/${termFile(t)}.json`)));
  const posts = list.map((t, i) => (shards[i] && Object.hasOwn(shards[i], t) ? shards[i][t] : []));
  const missing = list.filter((t, i) => !posts[i].length);
  const order = posts.slice().sort((x, y) => x.length - y.length);
  let rows = order[0];
  for (const p of order.slice(1)) { const s = new Set(p); rows = rows.filter(r => s.has(r)); }
  if (lo > 0 || hi < 3000) {
    const years = await load(ENV, 'mcp/years.json');
    if (!years) throw new Error('search years missing');
    rows = rows.filter(r => years[r] >= lo && years[r] <= hi);
  }
  const hits = rows;
  const top = hits.slice(0, limit);
  const chunks = new Map();
  await Promise.all([...new Set(top.map(r => Math.floor(r / CHUNK)))].map(k => load(ENV, `mcp/rows/${k}.json`).then(c => chunks.set(k, c))));
  const results = top.map(r => {
    const [id, year, name, cit] = (chunks.get(Math.floor(r / CHUNK)) || [])[r % CHUNK] || [];
    if (!id) throw new Error('search rows missing');
    return { id, name, citation: cit || null, year: year || null, url: caseUrl(id) };
  });
  return {
    query: q, total: hits.length, returned: results.length,
    ...(missing.length ? { note: `No case name has ${missing.map(t => `"${t}"`).join(', ')}.` } : {}),
    results
  };
}

async function getCase(a) {
  const id = caseId(a.case_id);
  const c = await caseFile(id);
  if (!c) throw new UserError(`No case "${id}" on Lex Constitutio. Use search_cases to find its id.`);
  const year = c.y || parseInt(String(c.dec || '').slice(0, 4), 10) || 0;
  const [flag, cit, ov, docs] = await Promise.all([flagOf(id), citatorRecord(id, year), overruledInfo(id), caseDoctrines(id)]);
  const out = {
    id, name: c.n, citation: c.cit || null, decided: c.dec || null, term: c.t || null, docket: c.d && c.d !== 'None' ? c.d : null,
    url: caseUrl(id),
    question: c.q || null,
    summary: c.ds || null,
    holding: c.h || null,
    sources: { question_and_summary: c.ds || c.q ? 'Oyez (CC BY-NC 4.0)' : null, holding: c.h ? 'supremecourt.gov' : null },
    links: Object.fromEntries([['opinion_pdf', c.pdf], ['justia', c.ju], ['transcript', c.tr]].filter(([, v]) => v)),
    citator: {
      flag: flag ? flag.label : null,
      later_decisions_citing: cit ? cit.n || 0 : 0,
      discussed_in_depth_by: cit ? cit.dp || 0 : 0,
      followed_or_reaffirmed_by: cit ? cit.p || 0 : 0,
      first_negative_treatment: cit && cit.f && cit.f[0] ? { confidence: 'uncertain', treatment: TREAT[cit.f[0][0]] || cit.f[0][0], by: cit.f[0][1], year: cit.f[0][2], sentence: cit.f[0][3] || null, by_url: caseUrl(cit.f[0][1]) } : null,
      ...ov
    },
    doctrines: docs
  };
  if (out.citator.first_negative_treatment) out.citator.first_negative_treatment.by_name = (await caseRow(out.citator.first_negative_treatment.by)).name;
  return out;
}

const DOC_WHY = [[1, 'Leading case'], [8, 'Named in the summary'], [64, 'Question presented names it'], [128, 'Matched by citations'], [16, 'Key case in a broader section'], [32, 'Question presented (AI)'], [2, 'Topic tag (AI)'], [4, 'Supreme Court Database issue']];
const why = b => (DOC_WHY.find(([bit]) => b & bit) || [0, 'Listed'])[1];

async function caseDoctrines(id) {
  const [R, X] = await Promise.all([load(ENV, `case-doctrines/${fnv(id)[0]}.js`), load(ENV, 'doctrines-index.js')]);
  const rows = R && Object.hasOwn(R, id) ? R[id] : [];
  const byId = new Map(((X && X.d) || []).map(d => [d[0], d]));
  return rows.map(([did, b]) => ({ id: did, name: (byId.get(did) || [])[1] || did, why: why(b), url: doctrineUrl(did) }))
    .sort((x, y) => (y.why === 'Leading case') - (x.why === 'Leading case'));
}

async function citingDecisions(a) {
  const id = caseId(a.case_id);
  const c = await caseFile(id);
  if (!c) throw new UserError(`No case "${id}" on Lex Constitutio. Use search_cases to find its id.`);
  const rec = await citatorRecord(id, c.y || parseInt(String(c.dec || '').slice(0, 4), 10) || 0);
  const limit = int(a.limit, 10, 1, 20);
  const part = a.opinion ?? 'any';
  const types = { any: /.*/, court: /m/, concurrence: /[cx]/, dissent: /[dx]/, separate_only: /^[cdx]+$/, unknown: /^$/ };
  if (!Object.hasOwn(types, part)) throw new UserError('Unknown opinion filter.');
  const want = { any: null, negative: 'olq', overruling: 'o', limited: 'l', questioned: 'q', distinguished: 'd', followed: 'f', cited: 'c' }[a.treatment || 'any'];
  if (want !== null && typeof want !== 'string') throw new UserError('Unknown treatment.');
  const listed = rec?.l || [];
  const parts = listed.length ? await load(ENV, `citator-parts/${rec.shardYear}.js`) : null;
  const where = r => parts?.[id]?.[r[0]] || '';
  const kinds = { m: 'court_or_plurality', c: 'concurrence', d: 'dissent', x: 'concurrence_and_dissent_in_part' };
  // Placement is for the citation as a whole. It cannot identify which
  // opinion supplied a particular excerpt in a mixed decision.
  let l = listed.map(r => r[3] !== 'c' && types.separate_only.test(where(r)) ? [r[0], r[1], r[2], 'c', r[4]] : r)
    .filter(r => types[part].test(where(r)) && (!want || want.includes(r[3])));
  const sort = a.sort || 'depth';
  l = l.slice().sort(sort === 'newest' ? (x, y) => y[1] - x[1] : sort === 'oldest' ? (x, y) => x[1] - y[1] : (x, y) => y[2] - x[2] || y[1] - x[1]);
  const top = l.slice(0, limit);
  const names = await rowsFor(top.map(r => r[0]));
  return {
    case: { id, name: c.n, citation: c.cit || null, url: caseUrl(id) },
    flag: (await flagOf(id) || {}).label || null,
    total_citing: rec ? rec.n || 0 : 0, listed: listed.length, list_truncated: (rec?.n || 0) > listed.length,
    court: 'Supreme Court of the United States', matching: l.length, returned: top.length,
    note: 'Filters and matching counts cover the listed decisions only. Opinion types locate citations across the decision, not the source of a particular excerpt. Depth counts sentences across all opinions. Computed treatment is uncertain. Check the passage and the holding before relying on it.',
    decisions: top.map((r, i) => ({ id: r[0], name: names[i].name, citation: names[i].citation, year: r[1],
      decided: names[i].decided || null, cited_in: where(r) ? [...where(r)].map(k => kinds[k]) : ['unknown'],
      treatment: TREAT[r[3]] || r[3], confidence: r[3] === 'c' ? 'citation_only' : 'uncertain',
      sentences: r[2], sentence: r[4] || null, url: caseUrl(r[0]) }))
  };
}

async function checkFlags(a) {
  const all = [...new Set((Array.isArray(a.case_ids) ? a.case_ids : []).map(caseId))], ids = all.slice(0, MAX_FLAG_IDS);
  if (!ids.length) throw new UserError('case_ids is empty.');
  const rows = await Promise.all(ids.map(async id => {
    const c = await caseFile(id);
    if (!c) return { id, found: false, error: 'No such case on Lex Constitutio, so nothing is known about its treatment. Use search_cases to find its id.' };
    const flag = await flagOf(id);
    return { id, found: true, name: c.n, flag: flag ? flag.label : null, url: caseUrl(id) };
  }));
  return {
    note: 'For a case that was found, no flag means the site knows of no negative treatment. "Possibly limited", "Questioned" and "Relies on overruled precedent" are computed and can be wrong.',
    ...(all.length > ids.length ? { not_checked: all.slice(MAX_FLAG_IDS), warning: `Only the first ${MAX_FLAG_IDS} ids were checked. Ask again for those in not_checked.` } : {}),
    cases: rows
  };
}

async function listDoctrines(a) {
  const X = await load(ENV, 'doctrines-index.js');
  if (!X) throw new Error('doctrine index missing');
  const groups = Object.fromEntries(X.groups);
  const ws = words(a.query || '');
  const g = a.group ? String(a.group) : '';
  if (g && !groups[g]) throw new UserError(`Unknown group. Groups: ${Object.keys(groups).join(', ')}.`);
  const d = X.d.filter(r => (!g || r[2] === g) && ws.every(w => fold(r[1] + ' ' + r[3]).includes(w)));
  return {
    total: d.length,
    doctrines: d.map(r => ({ id: r[0], name: r[1], group: groups[r[2]] || r[2], description: r[3], cases: r[4], articles: r[5], url: doctrineUrl(r[0]) }))
  };
}

async function articleRows(ids) {
  // title and citation from the small search-engine files (data/seo/a/), never the abstract
  return Promise.all(ids.map(async id => {
    const S = await load(ENV, `seo/a/${fnv(id)}.json`);
    const r = S && Object.hasOwn(S, id) ? S[id] : null;
    const title = r ? String(r[0]).replace(/\s*\|\s*Lex Constitutio\s*$/, '') : null;
    const p = r && /<p>([^<]*)<\/p>/.exec(r[2] || '');
    return { id, title, citation: p ? p[1].replace(/&amp;/g, '&').replace(/&#x27;|&#39;/g, "'").replace(/&quot;/g, '"') : null, url: articleUrl(id) };
  }));
}

async function getDoctrine(a) {
  const did = String(a.doctrine_id || '').trim().toLowerCase();
  if (!DOC_ID.test(did)) throw new UserError('doctrine_id must be an id from list_doctrines, e.g. "judicial-review".');
  const X = await load(ENV, 'doctrines-index.js');
  const d = X && X.d.find(r => r[0] === did);
  if (!d) throw new UserError(`No doctrine "${did}". Use list_doctrines.`);
  const L = (await load(ENV, `doctrine-lists/${did}.js`)) || {};
  const limit = int(a.limit, 10, 1, 20), na = int(a.articles, 3, 0, 8);
  const cs = (L.c || []).slice().sort((x, y) => (y[1] & 1) - (x[1] & 1));   // leading cases first, then the page's order
  const top = cs.slice(0, limit);
  const [rows, arts] = await Promise.all([rowsFor(top.map(r => r[0])), articleRows((L.a || []).slice(0, na).map(r => r[0]))]);
  return {
    id: did, name: d[1], group: (Object.fromEntries(X.groups))[d[2]] || d[2], description: d[3], url: doctrineUrl(did),
    total_cases: cs.length, total_articles: (L.a || []).length,
    cases: rows.map((r, i) => ({ ...r, why: why(top[i][1]) })),
    articles: arts
  };
}

async function scholarship(a) {
  const id = caseId(a.case_id);
  const c = await caseFile(id);
  if (!c) throw new UserError(`No case "${id}" on Lex Constitutio. Use search_cases to find its id.`);
  const ix = (await load(ENV, 'ft-index.js')) || {};
  const y = c.y || parseInt(String(c.dec || '').slice(0, 4), 10) || 0;
  let list = null;
  for (const yy of [y, y - 1, y + 1]) {
    if (!(ix.case || []).includes(String(yy))) continue;
    const F = await load(ENV, `ft/case-${yy}.js`);
    if (F && Object.hasOwn(F, id)) { list = F[id]; break; }
  }
  list = (list || []).slice().sort((p, q) => q[1] - p[1]);
  const limit = int(a.limit, 5, 1, 10);
  const top = list.slice(0, limit);
  const rows = await articleRows(top.map(r => r[0]));
  return {
    case: { id, name: c.n, citation: c.cit || null, url: caseUrl(id) },
    total: list.length,
    note: 'Titles and links only. "mentions" counts how often the article\'s text cites the case.',
    articles: rows.map((r, i) => ({ ...r, mentions: top[i][1] }))
  };
}

const ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX', 'XXI', 'XXII', 'XXIII', 'XXIV', 'XXV', 'XXVI', 'XXVII'];
const ORD = ['', 'first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth', 'eleventh', 'twelfth', 'thirteenth', 'fourteenth', 'fifteenth', 'sixteenth', 'seventeenth', 'eighteenth', 'nineteenth', 'twentieth', 'twenty-first', 'twenty-second', 'twenty-third', 'twenty-fourth', 'twenty-fifth', 'twenty-sixth', 'twenty-seventh'];

async function constitution(a) {
  const q = String(a.query || '').trim();
  if (!q) throw new UserError('query is empty.');
  const K = await load(ENV, 'mcp/constitution.json');
  if (!K) throw new Error('constitution text missing');
  const U = K.units;
  const unit = u => ({ id: u.id, label: u.label, text: u.text });
  const out = hits => ({ source: 'Text: National Archives', url: `${SITE}/#/corner/constitution`, returned: hits.length, clauses: hits.map(unit) });
  const byId = U.filter(u => u.id === q.toLowerCase());
  if (byId.length) return out(byId);
  // "Fourteenth Amendment", "Amendment 14", "14th Amendment" -> Amendment XIV ...
  let label = fold(q).replace(/\s+/g, ' ');
  label = label.replace(/\b(\d{1,2})(?:st|nd|rd|th)? amendment\b|\bamendment (\d{1,2})\b/, (m, x, y) => `amendment ${ROMAN[+(x || y)] || m}`.toLowerCase());
  const oi = ORD.findIndex((o, i) => i && new RegExp(`\\b${o} amendment\\b`).test(label));
  if (oi > 0) label = label.replace(new RegExp(`\\b${ORD[oi]} amendment\\b`), `amendment ${ROMAN[oi].toLowerCase()}`);
  label = label.replace(/\bart(?:icle|\.)? (\d)\b/, (m, x) => `article ${ROMAN[+x].toLowerCase()}`).replace(/\bsec(?:tion|\.)? /, 'section ').replace(/\bcl(?:ause|\.)? /, 'clause ');
  const lab = U.filter(u => fold(u.label) === label || fold(u.label).startsWith(label + ','));
  if (lab.length) return out(lab.slice(0, 12));
  const ws = words(q);
  if (!ws.length) throw new UserError('Give a clause id, a label or words to find.');
  const hits = U.filter(u => ws.every(w => fold(u.text + ' ' + u.label + ' ' + (u.alias || '')).includes(w)));
  return out(hits.slice(0, 8));
}

/* -------------------------------------------------------------- protocol */
const rpcError = (id, code, message) => ({ jsonrpc: '2.0', id: id === undefined ? null : id, error: { code, message } });
const rpcResult = (id, result) => ({ jsonrpc: '2.0', id, result });

async function handle(msg) {
  if (!msg || typeof msg !== 'object' || msg.jsonrpc !== '2.0' || typeof msg.method !== 'string') {
    if (msg && typeof msg === 'object' && ('result' in msg || 'error' in msg)) return null;   // a client's response: nothing to say
    return rpcError(msg && msg.id, -32600, 'Invalid Request');
  }
  const isNote = !('id' in msg);
  const { id, method } = msg;
  const params = msg.params && typeof msg.params === 'object' ? msg.params : {};
  if (isNote) return null;   // notifications/initialized, notifications/cancelled, ...
  switch (method) {
    case 'initialize': {
      const want = params.protocolVersion;
      return rpcResult(id, {
        protocolVersion: VERSIONS.includes(want) ? want : VERSIONS[0],
        capabilities: { tools: { listChanged: false } },
        serverInfo: SERVER,
        instructions: INSTRUCTIONS
      });
    }
    case 'ping': return rpcResult(id, {});
    case 'tools/list':
      return rpcResult(id, { tools: TOOLS.map(({ run, ...t }) => t) });
    case 'tools/call': {
      const t = TOOLS.find(x => x.name === params.name);
      if (!t) return rpcError(id, -32602, `Unknown tool: ${params.name}`);
      const args = params.arguments && typeof params.arguments === 'object' && !Array.isArray(params.arguments) ? params.arguments : {};
      try {
        const data = await t.run(args);
        return rpcResult(id, { content: [{ type: 'text', text: JSON.stringify(data, null, 1) }], isError: false });
      } catch (e) {
        const text = e instanceof UserError ? e.message : 'Lex Constitutio could not read its data just now. Please try again shortly.';
        if (!(e instanceof UserError)) console.error(t.name, e && e.stack || e);
        return rpcResult(id, { content: [{ type: 'text', text }], isError: true });
      }
    }
    case 'resources/list': return rpcResult(id, { resources: [] });
    case 'prompts/list': return rpcResult(id, { prompts: [] });
    default: return rpcError(id, -32601, `Method not found: ${method}`);
  }
}

/* ------------------------------------------------------------------ HTTP */
const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type, Accept, Mcp-Session-Id, Mcp-Protocol-Version, Last-Event-ID',
  'Access-Control-Max-Age': '86400'
};
const json = (body, status = 200, extra = {}) => new Response(body == null ? null : JSON.stringify(body), {
  status, headers: { ...CORS, ...(body == null ? {} : { 'Content-Type': 'application/json' }), 'Cache-Control': 'no-store', ...extra }
});

const local = new Map();   // fallback rate limit per isolate: ip -> [windowStart, count]
async function allowed(env, ip) {
  if (env && env.LIMITER && typeof env.LIMITER.limit === 'function') {
    try { return (await env.LIMITER.limit({ key: ip })).success; } catch (e) { /* fall through */ }
  }
  const now = Date.now(), w = local.get(ip);
  if (!w || now - w[0] > RATE.period * 1000) { local.set(ip, [now, 1]); if (local.size > 5000) local.clear(); return true; }
  return ++w[1] <= RATE.limit;
}

const INFO = `<!doctype html><meta charset="utf-8"><title>Lex Constitutio MCP server</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<style>body{font:16px/1.5 system-ui,sans-serif;max-width:40rem;margin:3rem auto;padding:0 1rem}code{background:#eee;padding:0 .3em}</style>
<h1>Lex Constitutio MCP server</h1>
<p>This address is for AI apps, not browsers. Add <code>${SITE}/mcp</code> as a custom connector (remote MCP server, no sign-in) in
Claude, ChatGPT or another app that supports the Model Context Protocol. It can then search the site's Supreme Court cases, citator,
doctrine pages, scholarship links and the Constitution's text. It only reads public data.</p>
<p><a href="${SITE}/">Back to Lex Constitutio</a></p>`;

async function serve(request, env) {
  ENV = env || {};
  const url = new URL(request.url);
  if (!/^\/mcp\/?$/.test(url.pathname)) return json({ error: 'not found' }, 404);
  if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });
  if (request.method === 'GET') {
    if ((request.headers.get('Accept') || '').includes('text/html')) return new Response(INFO, { headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'public, max-age=3600' } });
    return json(null, 405, { Allow: 'POST, OPTIONS' });   // no server-to-client stream
  }
  if (request.method !== 'POST') return json(null, 405, { Allow: 'POST, OPTIONS' });

  const ip = request.headers.get('CF-Connecting-IP') || 'local';
  if (!(await allowed(env, ip))) return json(rpcError(null, -32000, 'Too many requests: the limit is 60 a minute. Please wait a minute.'), 429, { 'Retry-After': '60' });

  const ver = request.headers.get('Mcp-Protocol-Version');
  if (ver && !VERSIONS.includes(ver)) return json(rpcError(null, -32600, `Unsupported MCP-Protocol-Version: ${ver}`), 400);
  if (!/application\/json/i.test(request.headers.get('Content-Type') || '')) return json(rpcError(null, -32700, 'Content-Type must be application/json'), 415);
  const len = +(request.headers.get('Content-Length') || 0);
  if (len > MAX_BODY) return json(rpcError(null, -32600, 'Request too large'), 413);
  const raw = await request.text();
  if (raw.length > MAX_BODY) return json(rpcError(null, -32600, 'Request too large'), 413);
  let body;
  try { body = JSON.parse(raw); } catch (e) { return json(rpcError(null, -32700, 'Parse error'), 400); }

  if (Array.isArray(body)) {
    if (!body.length || body.length > MAX_BATCH) return json(rpcError(null, -32600, `Batches take 1 to ${MAX_BATCH} messages`), 400);
    const out = (await Promise.all(body.map(handle))).filter(Boolean);
    return out.length ? json(out) : json(null, 202);
  }
  const out = await handle(body);
  return out ? json(out) : json(null, 202);
}

export default {
  async fetch(request, env) {
    try {
      return await serve(request, env);
    } catch (e) {
      console.error(e && e.stack || e);
      return json(rpcError(null, -32603, 'Internal error'), 500);
    }
  }
};

