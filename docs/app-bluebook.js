/* Bluebook citations for cases (window.LexCite). Case names follow Bluebook rule 10.2 for citation sentences: first party on
   each side, no "et al." or procedural descriptions, surnames only for individuals (when the first word is a known given name),
   "State of" and "The" dropped, words in tables T6 and T10 abbreviated, well-known agency initials. Reporter cites add the
   nominative reporter for 1-90 U.S. (Dall., Cranch, Wheat., Pet., How., Black, Wall.). Decisions without a reporter cite get the
   slip-opinion form with the docket number and full date. LexCite.copy() puts both plain text and italic HTML on the clipboard.
   Used by the case page "Copy citation" button (app.js), circuit case pages (app-circuits.js) and the opinion reader's pin cites
   (app-opinion.js). */
(function () {
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  // T6 (case names and institutional authors). Plurals are formed from these: Bd. -> Bds., Comm'r -> Comm'rs.
  const T6 = {
    Academy: 'Acad.', Administration: 'Admin.', Administrative: 'Admin.', Agricultural: 'Agric.', Agriculture: 'Agric.', Associate: 'Assoc.', Associated: 'Assoc.', Administrator: "Adm'r", Administratrix: "Adm'x", America: 'Am.', American: 'Am.',
    Association: "Ass'n", Atlantic: 'Atl.', Authority: 'Auth.', Automobile: 'Auto.', Automotive: 'Auto.', Avenue: 'Ave.', Board: 'Bd.',
    Broadcasting: 'Broad.', Brotherhood: 'Bhd.', Brothers: 'Bros.', Building: 'Bldg.', Business: 'Bus.', Casualty: 'Cas.', Center: 'Ctr.', Centre: 'Ctr.',
    Central: 'Cent.', Chemical: 'Chem.', Coalition: 'Coal.', College: 'Coll.', Commission: "Comm'n", Commissioner: "Comm'r", Committee: 'Comm.', Commerce: 'Com.', Commercial: 'Com.', County: 'Cnty.',
    Communication: "Commc'n", Communications: "Commc'ns", Community: 'Cmty.', Company: 'Co.', Compensation: 'Comp.', Condominium: 'Condo.', Congress: 'Cong.', Congressional: 'Cong.',
    Consolidated: 'Consol.', Construction: 'Constr.', Continental: "Cont'l", Cooperative: 'Coop.', Corporation: 'Corp.', Correction: 'Corr.', Corrections: 'Corr.', Correctional: 'Corr.',
    Defense: 'Def.', Department: "Dep't", Detention: 'Det.', Development: 'Dev.', Director: 'Dir.', Distributing: 'Distrib.', Distributor: 'Distrib.',
    District: 'Dist.', Division: 'Div.', East: 'E.', Eastern: 'E.', Economic: 'Econ.', Economics: 'Econ.', Economy: 'Econ.', Education: 'Educ.', Educational: 'Educ.',
    Electric: 'Elec.', Electrical: 'Elec.', Electricity: 'Elec.', Electronic: 'Elec.', Engineer: "Eng'r", Engineering: "Eng'g", Enterprise: 'Enter.',
    Entertainment: 'Ent.', Environment: "Env't", Environmental: "Env't", Equality: 'Equal.', Equipment: 'Equip.', Examiner: "Exam'r", Exchange: 'Exch.',
    Executive: 'Exec.', Executor: "Ex'r", Executrix: "Ex'x", Federal: 'Fed.', Federation: "Fed'n", Fidelity: 'Fid.', Finance: 'Fin.', Financial: 'Fin.', Financing: 'Fin.',
    Foundation: 'Found.', General: 'Gen.', Government: "Gov't", Guaranty: 'Guar.', Hospital: 'Hosp.', Housing: 'Hous.', Importer: 'Imp.', Importation: 'Imp.',
    Incorporated: 'Inc.', Indemnity: 'Indem.', Independent: 'Indep.', Industry: 'Indus.', Industries: 'Indus.', Industrial: 'Indus.', Information: 'Info.',
    Institute: 'Inst.', Institution: 'Inst.', Insurance: 'Ins.', International: "Int'l", Investment: 'Inv.', Labor: 'Lab.', Laboratory: 'Lab.', Liability: 'Liab.',
    Limited: 'Ltd.', Litigation: 'Litig.', Machine: 'Mach.', Machinery: 'Mach.', Maintenance: 'Maint.', Management: 'Mgmt.', Manufacturer: 'Mfr.',
    Manufacturing: 'Mfg.', Maritime: 'Mar.', Market: 'Mkt.', Marketing: 'Mktg.', Mechanic: 'Mech.', Mechanical: 'Mech.', Medical: 'Med.', Medicine: 'Med.',
    Memorial: "Mem'l", Merchant: 'Merch.', Merchandise: 'Merch.', Merchandising: 'Merch.', Metropolitan: 'Metro.', Mortgage: 'Mortg.', Municipal: 'Mun.',
    Mutual: 'Mut.', National: "Nat'l", North: 'N.', Northern: 'N.', Northeast: 'Ne.', Northeastern: 'Ne.', Northwest: 'Nw.', Northwestern: 'Nw.',
    Number: 'No.', Organization: 'Org.', Organizing: 'Org.', Pacific: 'Pac.', Partnership: "P'ship", Personal: 'Pers.', Personnel: 'Pers.',
    Pharmaceutical: 'Pharm.', Pharmaceuticals: 'Pharms.', Preservation: 'Pres.', Probation: 'Prob.', Product: 'Prod.', Production: 'Prod.', Professional: 'Pro.',
    Property: 'Prop.', Protection: 'Prot.', Public: 'Pub.', Publication: "Publ'n", Publishing: "Publ'g", Railroad: 'R.R.', Railway: 'Ry.', Refining: 'Ref.',
    Regional: "Reg'l", Rehabilitation: 'Rehab.', Reproductive: 'Reprod.', Resource: 'Res.', Resources: 'Res.', Restaurant: 'Rest.', Retirement: 'Ret.',
    Road: 'Rd.', Savings: 'Sav.', School: 'Sch.', Schools: 'Schs.', Science: 'Sci.', Secretary: "Sec'y", Security: 'Sec.', Securities: 'Sec.', Service: 'Serv.',
    Shareholder: "S'holder", Social: 'Soc.', Society: "Soc'y", South: 'S.', Southern: 'S.', Southeast: 'Se.', Southeastern: 'Se.', Southwest: 'Sw.',
    Southwestern: 'Sw.', Steamship: 'S.S.', Street: 'St.', Subcommittee: 'Subcomm.', Surety: 'Sur.', System: 'Sys.', Systems: 'Sys.', Technology: 'Tech.',
    Telecommunication: 'Telecomm.', Telecommunications: 'Telecomms.', Telephone: 'Tel.', Telegraph: 'Tel.', Temporary: 'Temp.', Township: 'Twp.',
    Transcontinental: 'Transcon.', Transport: 'Transp.', Transportation: 'Transp.', Trustee: 'Tr.', Turnpike: 'Tpk.', Uniform: 'Unif.', University: 'Univ.',
    Utility: 'Util.', Utilities: 'Utils.', Village: 'Vill.', West: 'W.', Western: 'W.'
  };
  // T10 states and the cities T10 lists, abbreviated only when the place is not the whole party name
  const T10 = {
    Alabama: 'Ala.', Arizona: 'Ariz.', Arkansas: 'Ark.', California: 'Cal.', Colorado: 'Colo.', Connecticut: 'Conn.', Delaware: 'Del.', Florida: 'Fla.',
    Georgia: 'Ga.', Hawaii: 'Haw.', Illinois: 'Ill.', Indiana: 'Ind.', Kansas: 'Kan.', Kentucky: 'Ky.', Louisiana: 'La.', Maine: 'Me.', Maryland: 'Md.',
    Massachusetts: 'Mass.', Michigan: 'Mich.', Minnesota: 'Minn.', Mississippi: 'Miss.', Missouri: 'Mo.', Montana: 'Mont.', Nebraska: 'Neb.', Nevada: 'Nev.',
    'New Hampshire': 'N.H.', 'New Jersey': 'N.J.', 'New Mexico': 'N.M.', 'New York': 'N.Y.', 'North Carolina': 'N.C.', 'North Dakota': 'N.D.', Oklahoma: 'Okla.',
    Oregon: 'Or.', Pennsylvania: 'Pa.', 'Rhode Island': 'R.I.', 'South Carolina': 'S.C.', 'South Dakota': 'S.D.', Tennessee: 'Tenn.', Texas: 'Tex.',
    Vermont: 'Vt.', Virginia: 'Va.', Washington: 'Wash.', 'West Virginia': 'W. Va.', Wisconsin: 'Wis.', Wyoming: 'Wyo.', 'District of Columbia': 'D.C.',
    Baltimore: 'Balt.', Boston: 'Bos.', Chicago: 'Chi.', Dallas: 'Dall.', Detroit: 'Det.', Houston: 'Hous.', 'Los Angeles': 'L.A.', Miami: 'Mia.',
    Philadelphia: 'Phila.', Phoenix: 'Phx.', 'San Francisco': 'S.F.'
  };
  const ABBR = new Set([...Object.values(T6), ...Object.values(T10), 'Bros.', 'Corp.', 'Corps.', 'Assocs.', 'Cos.', 'Bds.', 'Schs.', 'Insts.', 'Indus.', 'Mfrs.', 'Prods.', 'Enters.']);
  const T10_KEYS = Object.keys(T10).sort((a, b) => b.length - a.length);
  // agencies and organizations commonly cited by their initials (rule 10.2.1(c), 6.1(b))
  const INITIALS = [
    ['National Labor Relations Board', 'NLRB'], ['Securities and Exchange Commission', 'SEC'], ['Federal Communications Commission', 'FCC'],
    ['Federal Trade Commission', 'FTC'], ['Environmental Protection Agency', 'EPA'], ['Equal Employment Opportunity Commission', 'EEOC'],
    ['Interstate Commerce Commission', 'ICC'], ['Federal Power Commission', 'FPC'], ['Federal Energy Regulatory Commission', 'FERC'],
    ['Federal Election Commission', 'FEC'], ['Immigration and Naturalization Service', 'INS'], ['Internal Revenue Service', 'IRS'],
    ['Food and Drug Administration', 'FDA'], ['Federal Deposit Insurance Corporation', 'FDIC'], ['Consumer Financial Protection Bureau', 'CFPB'],
    ['National Association for the Advancement of Colored People', 'NAACP'], ['American Civil Liberties Union', 'ACLU'],
    ['Federal Bureau of Investigation', 'FBI'], ['Central Intelligence Agency', 'CIA'], ['Commissioner of Internal Revenue', "Comm'r"]
  ];
  const INITIAL_SET = new Set(INITIALS.map(x => x[1]));
  // first words that mark a party as a person named in full ("Thomas Stanley" -> "Stanley"); anything else keeps its full name
  const GIVEN = new Set(('Aaron Abraham Adam Albert Alexander Alfred Alice Allen Alonzo Amos Andrew Ann Anna Anne Anthony Archibald Arthur Asa Augustus Barbara Benjamin '
    + 'Bernard Betty Caleb Carl Caroline Catherine Charles Charlotte Christopher Clarence Daniel David Dennis Donald Dorothy Ebenezer Edgar Edmund Edward Edwin Eli Elias '
    + 'Elijah Elisha Eliza Elizabeth Ellen Emily Emma Enoch Ephraim Ernest Ernesto Eugene Ezra Florence Francis Frank Frederick Gabriel George Gilbert Hannah Harold Harriet '
    + 'Harry Helen Henry Herbert Hiram Horace Horatio Howard Hugh Ira Isaac Isaiah Jacob James Jane Jesse John Jonathan Joseph Joshua Josiah Julia Kenneth Lawrence Levi '
    + 'Lewis Louis Lucy Luther Margaret Maria Martha Mary Matthew Michael Moses Nancy Nathan Nathaniel Noah Oliver Patrick Paul Peter Philip Ralph Raymond Reuben Richard '
    + 'Robert Roger Rufus Samuel Sarah Seth Silas Simon Solomon Stephen Susan Thaddeus Theodore Thomas Timothy Walter Warren William Willis Zachariah').split(' '));
  const BIZ = /\b(Co\.|Cos\.|Corp\.|Inc\.|Ltd\.|R\.R\.|Ry\.|Bros\.|Ass'n|Bank|Ins\.|Mfg\.|LLC|L\.L\.C\.|L\.P\.|PLC|N\.A\.)/;
  const KEEP_AFTER_COMMA = /^(Inc\.?|Ltd\.?|LLC|L\.L\.C\.|L\.P\.|LLP|L\.L\.P\.|N\.A\.|P\.C\.|PLC|S\.A\.|A\.G\.|Co\.|Corp\.)$/;
  const ROLE = /\s*,?\s*(?:et al\.?|et ux\.?|(?:and|&) (?:others|another)|etc\.?)\s*$/i;
  // a comma chunk that describes the party rather than naming it: "Williams, as Receiver ...", "Adams v. Russell, Warden"
  const DESCR = /^(?:[a-z]|et al|etc\b|Jr\.?$|Sr\.?$|No\.?\s*\d)|\b(?:Appell(?:ant|ee)s?|Petitioners?|Respondents?|Plaintiffs?|Defendants?|Claimants?|Intervenors?|Sheriff|Collector|Warden|Treasur\w+|Auditor|Attorney|Secretary|Governor|Judge|Marshal|Commissioners?|Executors?|Executrix|Administrat(?:ors?|rix)|Assignees?|Trustees?|Receivers?|Guardian|Next Friend|Mayor|Superintendent|Director|Comptroller|Postmaster|Clerk|Prosecutor|Solicitor|Officer|Agent|Survivors?|Heirs?|Widow|Minor|Infant|Partners?|Doing Business|Bankrupt|Others|Another)\b/;

  const words = (s, map) => s.replace(/\b[A-Z][A-Za-z]+\b/g, w => {
    if (map[w]) return map[w];
    if (/s$/.test(w) && map[w.slice(0, -1)] && !/s\.?$/.test(map[w.slice(0, -1)])) { const a = map[w.slice(0, -1)]; return /\.$/.test(a) ? a.slice(0, -1) + 's.' : a + 's'; }
    return w;
  });
  const titleCase = s => /[a-z]/.test(s) ? s : s.toLowerCase().replace(/\b[a-z]/g, c => c.toUpperCase());

  function party(p, inVersus) {
    p = p.trim();
    // keep only the first chunk; corporate suffixes after a comma stay ("Servotronics, Inc."), and "Local 167, Int'l Bhd. ..."
    const parts = p.split(/\s*,\s*/);
    let out = parts[0];
    const person = s => GIVEN.has(s.split(/\s+/)[0]);
    for (let i = 1; i < parts.length; i++) {
      if (KEEP_AFTER_COMMA.test(parts[i])) { out += ', ' + parts[i]; continue; }
      // a name with commas in it ("Atchison, Topeka & Santa Fe Railway Co.") goes on; descriptions and further people stop it
      if (!parts[i] || DESCR.test(parts[i]) || person(parts[0]) || person(parts[i])) break;
      out += ', ' + parts[i];
    }
    p = out;
    for (let k = 0; k < 3; k++) p = p.replace(ROLE, '').replace(/\s+(Appellants?|Appellees?|Petitioners?|Respondents?|Plaintiffs?|Defendants?)$/i, '').trim();
    if (!p) return p;
    p = p.replace(/^The United States\b/, 'United States').replace(/^U\.\s?S\.$/, 'United States').replace(/^United States of America$/, 'United States');
    p = p.replace(/^(?:the )?People of the State of /i, '').replace(/^(?:the )?(State|Commonwealth) of /i, '').replace(/^(?:the )?People of /i, '');
    if (inVersus) p = p.replace(/^The\s+/i, '');
    const lessee = /^Lessee of (.+)$/.exec(p);
    if (lessee) p = lessee[1];
    // individuals: surname only
    const toks = p.split(/\s+/);
    if (toks.length >= 2 && toks.length <= 4 && GIVEN.has(toks[0]) && toks.slice(1).every(t => /^[A-Z]/.test(t)) && !BIZ.test(p) && !toks.some(t => T6[t] || T10[t])) {
      p = toks[toks.length - 1].replace(/,$/, '');
    }
    if (lessee) p = p + "'s Lessee";
    // several people on one side: the first ("Royal Gladding and Isaac T. Proud" -> "Gladding")
    { const ppl = p.split(/\s+(?:and|&)\s+/); if (ppl.length > 1 && ppl.slice(1).every(x => person(x) || /^[A-Z][a-z]+ (?:[A-Z]\. )*[A-Z][\w'-]+$/.test(x)) && !BIZ.test(p) && !ppl.some(x => x.split(/\s+/).some(w => T6[w] || T10[w]))) p = ppl[0].split(/\s+/).length > 1 ? ppl[0].split(/\s+/).pop() : ppl[0]; }
    for (const [full, ab] of INITIALS) if (p.includes(full)) p = p.replace(full, ab);
    // dotted agency initials as Bluebook writes them: E.E.O.C -> EEOC
    p = p.replace(/\b(?:[A-Z]\.){2,}[A-Z]\.?(?=\s|$)/g, x => { const bare = x.replace(/\./g, ''); return INITIAL_SET.has(bare) ? bare : x; });
    // drop a trailing place after a second "of" in a non-business name: "Board of Education of Topeka" -> "Bd. of Educ."
    const ofs = p.match(/ of /g);
    if (ofs && ofs.length >= 2 && !BIZ.test(words(p, T6))) {
      const m = / of ((?:the )?[A-Z][\w.'-]*(?: [A-Z][\w.'-]*)?)$/.exec(p);
      if (m && !/(City|Town|Village|County|Township|Borough|Parish|State|Commonwealth|Territory|University|College|School)$/.test(p.slice(0, m.index)) && !m[1].split(' ').some(w => T6[w] || T6[w.replace(/s$/, '')])) p = p.slice(0, m.index);
    }
    p = p.replace(/\band\b/g, '&');
    // geographic words (before T6, so "North Carolina" is N.C., not N. Carolina), unless the place is the whole party
    if (T10[p]) return p;   // the place is the party: "District of Columbia", "New York"
    const placeParty = /^(?:City|County|Town|Village|Borough|Township|Parish) of [A-Z][\w .'-]*$|^[A-Z][\w .'-]* (?:City|County|Parish)$/.test(p);
    if (!placeParty) for (const k of T10_KEYS) p = p.replace(new RegExp('\\b' + k + '\\b', 'g'), T10[k]);
    p = words(p, T6);
    // CourtListener short names use other abbreviations: "Nat. Bank" -> "Nat'l Bank", "Dept." -> "Dep't"
    p = p.replace(/\bNat\.(?= )/g, "Nat'l").replace(/\bDept\./g, "Dep't").replace(/\bInt\.(?= )/g, "Int'l").replace(/\bGovt\./g, "Gov't").replace(/\bCommn\./g, "Comm'n").replace(/\bCommr\./g, "Comm'r");
    // "Inc." is dropped when the name already shows it is a company
    const SUFFIX = /,? (?:Inc\.|Ltd\.|L\.L\.C\.|LLC|N\.A\.|F\.S\.B\.)$/;
    if (SUFFIX.test(p) && /(Co\.|Corp\.|Ass'n|Bros\.|R\.R\.|Ry\.|Ins\.)/.test(p.replace(SUFFIX, ''))) p = p.replace(SUFFIX, '');
    // close up adjacent initials (R. R. -> R.R.) and drop a stray final period ("Rugg.")
    p = p.replace(/\b([A-Z])\. (?=[A-Z]\.)/g, '$1.');
    const last = /(\S+)\.$/.exec(p);
    if (last && /^[A-Za-z]{4,}$/.test(last[1]) && !ABBR.has(last[1] + '.') && !ABBR.has(last[1].replace(/s$/, '') + '.')) p = p.slice(0, -1);
    return p.trim();
  }

  function caseName(raw) {
    let n = titleCase(String(raw || '').replace(/\s*\(\d+\)$/, '').trim());
    const colon = /^(?:The )?([^:]+? Cases?)\s*:\s*/.exec(n);
    if (colon) return colon[1];
    n = n.split(/\s*;\s*/)[0];
    n = n.replace(/\s+(?:vs?\.?|cv\.)\s+/i, ' v. ');
    n = n.replace(/\bex rel\.?(?=\s)/gi, 'ex rel.');
    const m = /^(.*?),?\s+v\.\s+(.*)$/.exec(n);
    if (!m) {
      n = n.replace(/^(?:In the )?(?:Petition|Application|Matter) of\s+/i, 'In re ');
      const pre = /^(In re|Ex parte)\s+(.*)$/i.exec(n);
      if (pre) return `${pre[1]} ${party(pre[2], true)}`;
      return n.replace(/,.*$/, '').trim();
    }
    // "United States ex rel. Smith" keeps its relator
    const side = x => { const rel = /^(.*?),? ex rel\. (.*)$/.exec(x); return rel ? `${party(rel[1], true)} ex rel. ${party(rel[2], true)}` : party(x, true); };
    return `${side(m[1])} v. ${side(m[2])}`;
  }

  // nominative reporters for 1-90 U.S.
  const NOMINATIVE = [[4, 0, 'Dall.'], [13, 4, 'Cranch'], [25, 13, 'Wheat.'], [41, 25, 'Pet.'], [65, 41, 'How.'], [67, 65, 'Black'], [90, 67, 'Wall.']];
  function reporter(cite) {
    const m = /^(\d+) (U\.S\.|S\. ?Ct\.|L\. ?Ed\. ?2d|F\.(?: ?\dd| ?4th)?|F\. App'x|F\. Supp\.(?: ?\dd)?|U\.S\. App\. D\.C\.|Ill\.(?: 2d)?|Mass\.|N\.H\.|Vt\.|N\.J\.|Va\.|Ga\.|S\.C\.|Del\.|N\.E\.(?: ?[23]d)?|A\.(?: ?[23]d)?|S\.E\.(?: ?2d)?) (\d+)$/.exec(String(cite || '').trim());
    if (!m) return null;
    const rep = m[2].replace(/^S\. ?Ct\.$/, 'S. Ct.').replace(/^F\. (\dd|4th)$/, 'F.$1');
    let vol = m[1];
    if (rep === 'U.S.' && +vol <= 90) { const r = NOMINATIVE.find(x => +vol <= x[0]); if (r) vol = `${vol} U.S. (${+vol - r[1]} ${r[2]})`; return { lead: vol, page: m[3], rep }; }
    return { lead: `${vol} ${rep}`, page: m[3], rep };
  }
  const MON = ['Jan.', 'Feb.', 'Mar.', 'Apr.', 'May', 'June', 'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.', 'Dec.'];
  const fullDate = d => { const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(d || ''); return m ? `${MON[+m[2] - 1]} ${+m[3]}, ${m[1]}` : ''; };
  const pinRange = pin => String(pin || '').replace(/^(\d+)-(\d+)$/, (x, a, b) => a.length === b.length && a.length > 2 && a.slice(0, -2) === b.slice(0, -2) ? `${a}-${b.slice(-2)}` : x);

  /* build({ name, cite, docket, date, year, court, pin }) -> { text, html, name } or null when no citation can be formed.
     court: '' for the Supreme Court, else the Bluebook court ("9th Cir."). docket is the bare number ("23-719"). */
  function build(o) {
    const name = caseName(o.name);
    if (!name) return null;
    const r = reporter(o.cite);
    const yr = String(o.year || (o.date || '').slice(0, 4) || '');
    const pin = pinRange(o.pin);
    let body, paren;
    if (r) {
      body = `${r.lead} ${r.page}${pin && pin !== r.page ? ', ' + pin : ''}`;
      if (!yr) return null;
      paren = `(${o.court ? o.court + ' ' : ''}${yr})`;
    } else {
      const dk = String(o.docket || '').replace(/^(?:(?:Docket|Case|Civil Action|Criminal Action)\s+)*(?:Nos?[.:]?\s*(?=\S))?/i, '').trim();
      const dt = fullDate(o.date);
      if (!dk || !dt) return null;
      body = `No. ${dk}${pin ? ', slip op. at ' + pin : ''}`;
      paren = `(${o.court || 'U.S.'} ${dt})`;
    }
    const tail = `, ${body} ${paren}`;
    return { name, text: name + tail, html: `<i>${esc(name)}</i>${esc(tail)}`, hasReporter: !!r };
  }
  function scotus(c, opts) {
    opts = opts || {};
    const cite = opts.cite && reporter(opts.cite) && (!reporter(c.cit) || reporter(c.cit).rep !== 'U.S.') ? opts.cite : c.cit;
    return build({ name: c.n, cite, docket: c.d && c.d !== 'None' ? c.d : '', date: c.dec, year: c.dec ? c.dec.slice(0, 4) : c.y, pin: opts.pin });
  }
  async function copy(cite) {
    const text = typeof cite === 'string' ? cite : cite.text, html = typeof cite === 'string' ? '' : cite.html;
    try {
      if (html && window.ClipboardItem && navigator.clipboard && navigator.clipboard.write) {
        await navigator.clipboard.write([new ClipboardItem({ 'text/plain': new Blob([text], { type: 'text/plain' }), 'text/html': new Blob([html], { type: 'text/html' }) })]);
        return true;
      }
    } catch (e) { /* fall back to plain text */ }
    try { await navigator.clipboard.writeText(text); return true; } catch (e) { return false; }
  }

  /* A "Copy citation" button. get(pin) returns a citation; pin comes from the reader's current selection (LexCite.pinSource). */
  let note = null;
  function flash(btn, cite, ok) {
    if (!note) { note = document.createElement('div'); note.className = 'cite-note'; note.setAttribute('role', 'status'); document.body.appendChild(note); }
    note.innerHTML = `${ok ? 'Copied' : 'Copy this'}: ${cite.html}`;
    note.hidden = false;
    const r = btn.getBoundingClientRect(), w = Math.min(380, innerWidth - 16);
    note.style.maxWidth = w + 'px';
    note.style.left = Math.max(8, Math.min(r.left, innerWidth - note.offsetWidth - 8)) + scrollX + 'px';
    note.style.top = r.bottom + 6 + scrollY + 'px';
    clearTimeout(flash.t); flash.t = setTimeout(() => { note.hidden = true; }, ok ? 3500 : 9000);
  }
  function button(el, get) {
    if (!el) return;
    const first = get('');
    if (!first) { el.innerHTML = ''; return; }
    el.innerHTML = `<button type="button" class="btn btn-ghost btn-sm cite-copy" title="${esc(first.text)}. Select text in the opinion first to add a pin cite.">❝ Copy citation</button>`;
    const b = el.querySelector('button');
    b.addEventListener('mousedown', e => e.preventDefault());   // keep a selection in the opinion
    b.addEventListener('click', () => {
      const pin = api.pinSource ? api.pinSource() : '';
      const c = get(pin) || get('');
      copy(c).then(ok => flash(b, c, ok));
    });
  }
  addEventListener('hashchange', () => { if (note) note.hidden = true; });

  const api = { caseName, build, scotus, copy, button, pinSource: null };
  window.LexCite = api;
})();
