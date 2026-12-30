/* Statutes > Agency decisions, the collections with full text. Called by app-agency.js.
     bia   Immigration: precedent decisions of the Board of Immigration Appeals and the Attorney General (I&N Dec.)
     flra  Federal employees: decisions of the Federal Labor Relations Authority (on hold: no tab leads to it yet)
   Routes: #/code/agency/<bia|flra|mspb|ptab|oshrc|eab>[?v=<volume>&q=<name, citation or words>], #/code/agency/<bia|flra|mspb|ptab|oshrc|eab>/<volume>-<page>[?p=<printed page>]
     ptab  Patents: precedential and informative decisions of the Patent Trial and Appeal Board, all in v/all.json, with subjects
     eab   Environment: published decisions of the EPA's Environmental Appeals Board (E.A.D.), with court review
     oshrc Workplace safety: decisions of the Occupational Safety and Health Review Commission, by year
     mspb  Federal jobs: precedential decisions of the Merit Systems Protection Board, by year; an id is <year>-<document number>
     military  the Court of Appeals for the Armed Forces and Court of Military Appeals, under Cases, #/military-appeals[/<year>-c<n>],
           data in military/, built by scripts/military_appeals.py
     fisa    the Foreign Intelligence Surveillance Court and its Court of Review, under Cases, #/fisa-court[/<id>],
           data in site/fisa/, built by scripts/fisa_court.py
     trade   the Court of International Trade, under Cases, #/trade-court[/<year>-<slip opinion number>],
           data in trade/, built by scripts/trade_court.py
     claims  the Court of Federal Claims, a court and not an agency: its own page under Cases, #/federal-claims[/<year>-<docket>-<n>],
           data in claims/, built by scripts/federal_claims.py
   Data on the R2 mirror, agency/<bia|flra|mspb|ptab|oshrc|eab>/: index.json, names.json, v/<volume>.json, tx/<id>.json, built by scripts/build_bia.py,
   scripts/build_flra.py, scripts/mspb_decisions.py, scripts/ptab_decisions.py, scripts/oshrc_decisions.py and
   scripts/eab_decisions.py. The state boards' (#/code/state-agency/<wvgb|nytax|caperb|ncoah>) have the same files, from scripts/wv_grievances.py,
   scripts/ny_tax_appeals.py, scripts/ca_perb.py, scripts/nc_oah.py and scripts/or_luba.py. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt } = C;
  const BY = { BIA: 'Board of Immigration Appeals', 'A.G.': 'Attorney General', AAO: 'Administrative Appeals Office', 'D.D.': 'District Director', 'Comm.': 'Commissioner', 'Reg. Comm.': 'Regional Commissioner', 'R.C.': 'Regional Commissioner', 'A.C.': 'Assistant Commissioner', DIR: 'Director' };
  const SETS = {
    bia: { tab: 'Immigration', title: 'Immigration decisions', rep: 'I&N Dec.', home: 'https://www.justice.gov/eoir/ag-bia-decisions', by: 'U.S. Department of Justice, Executive Office for Immigration Review',
      intro: n => `Find and read ${n} precedent decisions of the Board of Immigration Appeals and the Attorney General, the rulings that bind immigration judges nationwide.`,
      hint: 'A name, 27 I&N Dec. 316, or headnote words', rx: /(\d{1,2})\s*I\s*&\s*N\.?\s*Dec\.?\s*(?:at\s*)?(\d{1,4})/i, name: n => 'Matter of ' + n, who: b => BY[b] || b, paren: r => `${r[2]} ${r[3]}`,
      no: r => r[4] ? 'Interim Decision ' + r[4] : '', site: 'justice.gov', file: 'Official PDF',
      later: "Later treatment comes only from the headnotes of later precedent decisions here. It doesn't show what a court of appeals or the Supreme Court did, so check before relying on a decision." },
    flra: { tab: 'Federal employees', title: 'Federal employee labor decisions', rep: 'FLRA', home: 'https://www.flra.gov/decisions/authority-decisions', by: 'U.S. Federal Labor Relations Authority',
      intro: n => `Find and read ${n} decisions of the Federal Labor Relations Authority on federal employees' unions: arbitration awards, bargaining disputes, unfair labor practices and elections.`,
      hint: 'A party, 74 FLRA 682, or 0-AR-6116', rx: /(\d{1,2})\s*F\.?L\.?R\.?A\.?\s*(?:at\s*)?(\d{1,4})/i, name: n => n, who: b => b, paren: r => r[3],
      no: r => [r[4] && 'Case ' + r[4], r[11] && `${r[0].split('-')[0]} FLRA No. ${r[11]}`].filter(Boolean).join(' · '), site: 'flra.gov', file: 'Official copy',
      later: "This page doesn't show later history: a court of appeals may have reviewed a decision, and the Authority may have overruled it." },
    mspb: { tab: 'Federal jobs', title: 'Federal employment appeals', years: true, home: 'https://www.mspb.gov/decisions/decisions.htm', by: 'U.S. Merit Systems Protection Board',
      intro: n => `Find and read ${n} precedential decisions of the Merit Systems Protection Board on removals, suspensions, whistleblowing and retirement in the federal civil service.`,
      hint: 'A name, 5 M.S.P.R. 280, or 2022 MSPB 36', rx: /(\d{1,4})\s*(M\.?\s?S\.?\s?P\.?\s?[RB]\.?)\s*(\d{1,4})/i, name: n => n, who: b => b, paren: r => r[3],
      no: r => [r[11], r[4] && 'Docket ' + r[4]].filter(Boolean).join(' · '), site: 'mspb.gov', file: 'Official PDF',
      later: "This page doesn't show later history: the Federal Circuit or another court may have reviewed a decision, and the Board may have overruled it." },
    ptab: { tab: 'Patents', title: 'Patent board decisions', years: true, one: true, home: 'https://www.uspto.gov/patents/ptab/precedential-informative-decisions', by: 'U.S. Patent and Trademark Office, Patent Trial and Appeal Board',
      intro: n => `Find and read the ${n} decisions the Patent Trial and Appeal Board has marked precedential or informative, by subject, party or case number. Precedential decisions bind the Board.`,
      hint: 'A party, a case number, or words', rx: /(?!)/, name: n => n, who: b => b, paren: r => `P.T.A.B. ${r[3]}`,
      no: r => r[11] ? `designated ${day(r[11])}` : '', site: 'uspto.gov', file: 'Official PDF',
      later: "The descriptions are the Office's own. This page doesn't show later history: the Federal Circuit may have reviewed a decision, and the Office can withdraw a designation." },
    eab: { tab: 'Environment', title: 'Environmental appeals decisions', rep: 'E.A.D.', home: 'https://yosemite.epa.gov/oa/EAB_Web_Docket.nsf/Board+Decisions?OpenPage', by: 'U.S. Environmental Protection Agency, Environmental Appeals Board',
      intro: n => `Find and read ${n} published decisions of the EPA's Environmental Appeals Board on permits and penalties under the Clean Air Act, the Clean Water Act and other environmental laws.`,
      hint: 'A name, 19 E.A.D. 231, or a statute', rx: /(\d{1,2})\s*E\.?\s?A\.?\s?D\.?\s*(?:at\s*)?(\d{1,4})/i, name: n => n, who: b => b, paren: r => `E.A.B. ${r[3]}`,
      no: r => r[4] ? 'Appeal ' + r[4] : '', site: 'epa.gov', file: "Board's page and PDF",
      later: "Court review is shown as the Board lists it. This page doesn't show whether the Board later changed course." },
    oshrc: { tab: 'Workplace safety', title: 'Workplace safety decisions', years: true, home: 'https://www.oshrc.gov/decisions/', by: 'U.S. Occupational Safety and Health Review Commission',
      intro: n => `Find and read ${n} decisions of the Occupational Safety and Health Review Commission, which hears employers' challenges to OSHA citations. Most date from 1972 to 1992.`,
      hint: 'A company or a docket number', rx: /(?!)/, name: n => n, who: b => b === 'Judge' ? 'Administrative law judge' : b, paren: r => `O.S.H.R.C. ${r[3]}`,
      no: () => '', site: 'oshrc.gov', file: "Commission's copy", scan: "The Commission's web copy lost its line breaks and some punctuation. Spaces, marks and paragraphs were restored here by software and can be wrong, so check a quotation against the Commission's copy.",
      later: "This page doesn't show later history: a court of appeals may have reviewed a decision, and the Commission may have overruled it." },
    claims: { tab: 'Court of Federal Claims', title: 'Court of Federal Claims', years: true, exact: true, root: '#/federal-claims', r2: 'https://opinions.lexconstitutio.com/claims/',
      crumbs: ['<a href="#/scotus">Cases</a>'], home: 'https://www.govinfo.gov/app/collection/uscourts/national/cofc', by: 'U.S. Government Publishing Office (GovInfo), from the court',
      intro: n => `Find and read ${n} opinions since 1863 of the court that hears money claims against the United States, first called the Court of Claims: takings of property, federal contracts and bid protests, pay and taxes.`,
      hint: 'A name, 13-821, 126 Fed. Cl. 1, or a judge', rx: /(\d{1,3})\s*(Fed\.?\s*Cl\.?|Cl\.?\s*Ct\.?|Ct\.?\s*Cl\.?)\s*(?:at\s*)?(\d{1,4})/i, series: m => /^f/i.test(m[2]) ? 'Fed. Cl.' : /^cl/i.test(m[2]) ? 'Cl. Ct.' : 'Ct. Cl.',
      name: n => n, who: b => /^Chief /.test(b) ? b : 'Judge ' + b,
      paren: r => /Cl\. (Ct\. )?\d/.test(r[13]) ? r[3] : `${r[10] < '1982-10' ? 'Ct. Cl.' : r[10] < '1992-11' ? 'Cl. Ct.' : 'Fed. Cl.'} ${day(r[10])}`,
      no: r => [!r[4] || r[13].startsWith('No. ') ? '' : 'No. ' + r[4], r[11]].filter(Boolean).join(' · '), site: 'govinfo.gov', file: 'Official PDF',
      other: { rx: /-c\d+$/, url: id => `https://www.courtlistener.com/opinion/${id.split('-c')[1]}/x/`, site: 'CourtListener', file: 'CourtListener copy' },
      also: ' Before 2014: <a href="https://www.courtlistener.com/" target="_blank" rel="noopener">CourtListener ↗</a>, Free Law Project (public domain).',
      later: 'Vaccine injury cases and one-line orders are not included, and before 2014 most opinions here are those the court published. Subjects since 2014 are the ones plaintiffs chose on filing; before that only takings, tax and tribal cases are marked. Appeals are shown only when the Federal Circuit’s decision is on this site, so check later history before relying on an opinion.' },
    military: { tab: 'Military appeals', title: 'Military appeals', years: true, exact: true, root: '#/military-appeals', r2: 'https://opinions.lexconstitutio.com/military/', up: 'Supreme Court review',
      crumbs: ['<a href="#/scotus">Cases</a>'], home: 'https://www.courtlistener.com/', by: 'CourtListener, Free Law Project',
      intro: n => `Find and read ${n} opinions since 1951 of the highest military court, the Court of Appeals for the Armed Forces, first called the Court of Military Appeals: searches, confessions, the right to counsel and fair trials for service members.`,
      hint: 'A name, 36 M.J. 337, or a judge', rx: /(\d{1,3})\s*(M\.?\s?J\.?|(?:U\.?\s?S\.?\s?)?C\.?\s?M\.?\s?A\.?)\s*(?:at\s*)?(\d{1,4})/i, series: m => /j/i.test(m[2]) ? 'M.J.' : 'C.M.A.',
      name: n => n, who: b => /^(Chief|Per) /.test(b) ? b : 'Judge ' + b,
      paren: r => (r[10] < '1994-10-05' ? 'C.M.A. ' : 'C.A.A.F. ') + (/ (M\.J\.|C\.M\.A\.) /.test(r[13]) ? r[3] : day(r[10])),
      no: r => [!r[4] || r[13].startsWith('No. ') ? '' : 'No. ' + r[4], r[11]].filter(Boolean).join(' · '), site: 'CourtListener', file: 'CourtListener copy',
      other: { rx: /./, url: id => `https://www.courtlistener.com/opinion/${id.split('-c')[1]}/x/`, site: 'CourtListener', file: 'CourtListener copy' },
      later: 'Names of children and of people described as victims of sexual offenses are replaced by initials here, as are some other personal details. Subjects are found by the words an opinion uses. Supreme Court review is shown for decisions the Court heard and decided; check later history before relying on an opinion.' },
    trade: { tab: 'Trade court', title: 'Court of International Trade', years: true, exact: true, root: '#/trade-court', r2: 'https://opinions.lexconstitutio.com/trade/',
      crumbs: ['<a href="#/scotus">Cases</a>'], home: 'https://www.govinfo.gov/app/collection/uscourts/national/cit', by: 'U.S. Government Publishing Office (GovInfo), from the court',
      intro: n => `Find and read ${n} opinions since 1938 of the court that hears challenges to tariffs and other trade rulings, called the Customs Court until 1980: the President’s power over tariffs, dumping and subsidy cases, and customs duties.`,
      hint: 'A name, 19 C.I.T. 1284, or a judge', rx: /(\d{1,4})\s*(C\.?\s?I\.?\s?T\.?|Cust\.?\s*Ct\.?|F\.?\s*Supp\.?(?:\s*[23]d)?)\s*(?:at\s*)?(\d{1,4})/i,
      series: m => /^cu/i.test(m[2]) ? 'Cust. Ct.' : /^c/i.test(m[2]) ? 'C.I.T.' : 'F. Supp.' + (/[23]d/i.exec(m[2]) || []).map(x => ' ' + x.toLowerCase()).join(''),
      name: n => n, who: b => /^Three/.test(b) ? b : 'Judge ' + b,
      paren: r => / (C\.I\.T|Cust\. Ct)\. /.test(r[13]) ? r[3] : (r[10] < '1980-11' ? 'Cust. Ct. ' : 'Ct. Int’l Trade ') + (/^\d/.test(r[13]) ? r[3] : day(r[10])),
      no: r => [!r[4] || r[13].startsWith('No. ') ? '' : (/^\d/.test(r[4]) ? 'No. ' : '') + r[4], r[11]].filter(Boolean).join(' · '), site: 'govinfo.gov', file: 'Official PDF',
      other: { rx: /-c\d+$/, url: id => `https://www.courtlistener.com/opinion/${id.split('-c')[1]}/x/`, site: 'CourtListener', file: 'CourtListener copy' },
      also: ' Before 2007: <a href="https://www.courtlistener.com/" target="_blank" rel="noopener">CourtListener ↗</a>, Free Law Project (public domain).',
      later: 'Short orders, judgments without an opinion and Customs Court rulings that only recorded the parties’ agreement are left out. The line under a name, since 2007, is the court’s own summary. Constitutional subjects are found by the words an opinion uses. Appeals are shown only when the higher court’s decision is on this site, so check later history before relying on an opinion.' },
    fisa: { tab: 'Foreign intelligence court', title: 'Foreign intelligence surveillance court', years: true, exact: true, whole: true, root: '#/fisa-court', r2: 'https://opinions.lexconstitutio.com/site/fisa/', from: 'The court',
      crumbs: ['<a href="#/scotus">Cases</a>'], home: 'https://www.fisc.uscourts.gov/public-filings', by: 'U.S. Foreign Intelligence Surveillance Court and Court of Review',
      intro: n => `Read ${n} public opinions and orders of the court that approves national security surveillance and of its Court of Review: telephone records, internet collection, the Fourth Amendment and the public’s right to see secret rulings.`,
      hint: 'A name, Misc. 13-02, 310 F.3d 717, or a judge', rx: /(\d{1,3})\s*(F\.?\s*3d|F\.?\s*Supp\.?\s*2d)\s*(?:at\s*)?(\d{1,4})/i, series: m => /supp/i.test(m[2]) ? 'F. Supp. 2d' : 'F.3d',
      name: n => n, who: b => /^Per /.test(b) ? b : 'Judge ' + b,
      paren: r => (r[14].includes('Court of Review') ? 'FISA Ct. Rev. ' : 'FISA Ct. ') + (/^\d/.test(r[13]) ? r[3] : day(r[10])),
      no: r => !r[4] || r[13] === r[4] || r[13] === 'No. ' + r[4] ? '' : /^N/.test(r[4]) ? r[4] : 'No. ' + r[4], site: 'fisc.uscourts.gov', file: 'Official PDF',
      scan: 'Blocks (█████) mark words the government blacked out before release. This text was read by software from pictures of the pages and can have misread letters, so check a quotation against the PDF.',
      other: { rx: /-c\d+$/, url: id => `https://www.courtlistener.com/opinion/${id.split('-c')[1]}/x/`, site: 'CourtListener', file: 'CourtListener copy' },
      also: ' Opinions printed in the reports: <a href="https://www.courtlistener.com/" target="_blank" rel="noopener">CourtListener ↗</a>, Free Law Project. October 2011 opinion: <a href="https://www.eff.org/document/october-3-2011-fisc-opinion-holding-nsa-surveillance-unconstitutional" target="_blank" rel="noopener">Electronic Frontier Foundation ↗</a>.',
      later: 'Most of this court’s work is secret. Scheduling orders are left out, and so are most Section 702 opinions, which the intelligence agencies publish on their own sites. Subjects are found by the words an opinion uses. Check later history before relying on an opinion.' }
  };
  // boards of the states, at #/code/state-agency/<set>
  Object.assign(SETS, {
    wvgb: { tab: 'West Virginia public employees', state: true, title: 'West Virginia public employee grievances', years: true, home: 'https://pegb.wv.gov/pages/database.aspx', by: 'West Virginia Public Employees Grievance Board',
      intro: n => `Find and read ${n} decisions of the West Virginia Public Employees Grievance Board, which hears state, school and university workers' disputes over dismissal, discipline, hiring, pay and transfers.`,
      hint: 'A name, a docket number, or words such as suspension', rx: /(?!)/, name: n => n, who: b => b, paren: r => `W. Va. Pub. Employees Grievance Bd. ${r[3]}`,
      no: () => '', site: 'pegb.wv.gov', file: "Board's PDF", scan: "This text was read by software from a picture of the typed page and has some misread letters, so check a quotation against the Board's PDF.",
      later: "Outcomes, topics, summaries and court review are the Board's own notes, and court review may be incomplete." },
    nytax: { tab: 'New York tax appeals', state: true, title: 'New York tax appeals', years: true, home: 'https://www.dta.ny.gov/decisions/', by: 'New York State Tax Appeals Tribunal', sum: 'Issue',
      intro: n => `Find and read ${n} decisions of the New York State Tax Appeals Tribunal, which hears appeals over state income, sales, corporation and other taxes.`,
      hint: 'A name, a DTA number, or words such as sales tax', rx: /(?!)/, name: n => n, who: b => b, paren: r => `N.Y. Tax App. Trib. ${r[3]}`,
      no: r => r[4], site: 'dta.ny.gov', file: "Tribunal's PDF",
      later: "This page doesn't show court review, so check whether a court confirmed or annulled a decision before relying on it." },
    caperb: { tab: 'California public employment', state: true, title: 'California public employment relations', years: true, home: 'https://perb.ca.gov/decisions/decision-search-browse-by-decision/', by: 'California Public Employment Relations Board', sum: 'Disposition', past: 'Later history',
      intro: n => `Find and read ${n} decisions of the California Public Employment Relations Board on unions, bargaining and unfair practices in schools, universities, cities, counties and state offices.`,
      hint: 'A name, a case number, or words such as retaliation', rx: /(?!)/, name: n => n, who: b => b, paren: r => `Cal. P.E.R.B. ${r[3]}`,
      no: r => r[4], site: 'perb.ca.gov', file: "Board's PDF", scan: "This text was read by software from a picture of the typed page and has some misread letters, so check a quotation against the Board's PDF.",
      later: "Descriptions and later history are the Board's own notes. Decisions marked not precedential, and some others, are only listed." },
    ncoah: { tab: 'North Carolina administrative judges', state: true, dated: true, title: 'North Carolina administrative law judge decisions', years: true, home: 'https://www.oah.nc.gov/administrative-law-judge-decisions', by: 'North Carolina Office of Administrative Hearings', sum: 'Issue',
      intro: n => `Find and read ${n} decisions of North Carolina administrative law judges on licenses, permits, benefits, state jobs and fines.`,
      hint: 'A name, a docket number, or words such as nursing', rx: /(?!)/, name: n => n, who: b => b, paren: r => `N.C. Off. Admin. Hrgs. ${r[3]}`,
      no: r => r[4], site: 'oah.nc.gov', file: "Office's file", scan: "This text was read by software from a picture of the typed page and has some misread letters, so check a quotation against the office's file.",
      later: "In cases begun before 2012 the judge usually recommended a decision and the agency made the final one. This page doesn't show what the agency or a court did next. Home addresses, many house numbers, private telephone numbers and certificates of service are left out." },
    orluba: { tab: 'Oregon land use', state: true, exact: true, title: 'Oregon land use appeals', years: true, home: 'https://www.oregon.gov/luba/Pages/Final-Opinions.aspx', by: 'Oregon Land Use Board of Appeals', sum: 'The decision under review',
      intro: n => `Find and read ${n} decisions of the Oregon Land Use Board of Appeals, which reviews what cities and counties decide on zoning, permits, subdivisions and growth plans.`,
      hint: 'A name, 28 Or LUBA 561, or words such as home occupation', rx: /(\d{1,3})\s*(Or\.?\s*LUBA)\s*(?:at\s*)?(\d{1,4})/i, series: () => 'Or LUBA', name: n => n, who: b => b, paren: r => /^\d/.test(r[13]) ? r[3] : `Or. LUBA ${r[3]}`,
      no: r => r[4], site: 'oregon.gov', file: "Board's PDF", scan: "This text was read by software from a picture of the page and has some misread letters, so check a quotation against the Board's PDF.",
      later: "Court review comes from the Board's own list, which may be incomplete. House numbers and private telephone numbers are left out." },
    paehb: { tab: 'Pennsylvania environment', state: true, exact: true, title: 'Pennsylvania environmental hearings', years: true, home: 'https://ehb.pa.gov/opinion-and-adjudication-volumes', by: 'Pennsylvania Environmental Hearing Board', sum: "The Board's synopsis",
      intro: n => `Find and read ${n} decisions of the Pennsylvania Environmental Hearing Board, which hears appeals from the state's environmental agency on permits, mining, water, waste and penalties.`,
      hint: 'A name, 1992 EHB 90, or words such as mining permit', rx: /((?:19|20)\d\d)\s*(E\.?H\.?B\.?)\s*(?:at\s*)?(\d{1,4})/i, series: () => 'EHB', name: n => n, who: b => b, paren: r => /^\d/.test(r[13]) ? "Pa. Env't Hearing Bd." : `Pa. Env't Hearing Bd. ${r[3]}`,
      no: r => r[4], site: 'ehb.pa.gov', file: "Board's volume", scan: "This text was read by software from a picture of the page and has some misread letters, so check a quotation against the Board's volume.",
      later: "This page doesn't show what a court did next. House numbers, private telephone numbers and lists of lawyers are left out." },
    caota: { tab: 'California tax appeals', state: true, title: 'California tax appeals', years: true, home: 'https://ota.ca.gov/opinions/', by: 'California Office of Tax Appeals', sum: 'The issues',
      intro: n => `Find and read ${n} opinions in California tax appeals: the State Board of Equalization's on franchise and income tax, and the Office of Tax Appeals' since 2018.`,
      hint: 'A name, 2019-OTA-408P, or words such as late filing penalty', rx: /(?!)/, name: n => n, who: b => b, paren: r => /SBE/.test(r[13]) ? 'Cal. State Bd. of Equalization' : 'Cal. Off. of Tax Appeals',
      no: r => r[4], site: 'ota.ca.gov', file: "Office's PDF", scan: "This text was typed or read from an old page and has some misread letters, so check a quotation against the office's PDF.",
      later: "An opinion marked not precedential may not be relied on as precedent. This page doesn't show what a court did next. House numbers and private telephone numbers are left out." },
    ctfoi: { tab: 'Connecticut public records', state: true, title: 'Connecticut freedom of information decisions', years: true, home: 'https://portal.ct.gov/foi/decisions/final-decisions/final-decisions', by: 'Connecticut Freedom of Information Commission', sum: 'The complaint',
      intro: n => `Find and read ${n} decisions of Connecticut's Freedom of Information Commission on public records and open meetings, from 1975 to 1985 and since 2012.`,
      hint: 'A name, 2023-0465, or words such as police report', rx: /(?!)/, name: n => n, who: b => b, paren: () => 'Conn. Freedom of Info. Comm’n',
      no: r => r[4], site: 'portal.ct.gov', file: "Commission's copy", scan: "This text was read from a picture of the pages and has some misread letters, so check a quotation against the Commission's copy.",
      later: "This page doesn't show what a court did next. The decisions of 1986 to 2011 are on the Commission's own site. Private addresses and telephone numbers are left out." },
    cawater: { tab: 'California water', state: true, dated: true, title: 'California water board decisions', years: true, home: 'https://www.waterboards.ca.gov/board_decisions/adopted_orders/', by: 'California State Water Resources Control Board', sum: 'Summary',
      intro: n => `Find and read ${n} decisions and orders of California's State Water Resources Control Board and its predecessors on water rights since the 1920s and on water quality since 1970.`,
      hint: 'A name, Decision 1485, WR 95-10, or words such as Mono Lake', rx: /(?!)/, name: n => n, who: b => b, paren: () => 'Cal. State Water Res. Control Bd.',
      no: r => r[4], site: 'waterboards.ca.gov', file: "Board's PDF", scan: "This text was read from a picture of typed pages and has some misread letters, so check a quotation against the Board's PDF.",
      later: "The Board treats the decisions it adopted itself as precedent, but not orders signed by its staff. This page doesn't show what a court or the Board did next. Private addresses and telephone numbers are left out." },
    ilpcb: { tab: 'Illinois environment', state: true, wait: true, title: 'Illinois pollution control decisions', years: true, home: 'https://pcb.illinois.gov/ClerksOffice/SearchCases', by: 'Illinois Pollution Control Board', sum: 'What the Board did',
      intro: n => `Find and read ${n} opinions of the Illinois Pollution Control Board since 1970 on pollution cases, permits, variances, landfills and environmental rules.`,
      hint: 'A name, PCB 73-313, or words such as landfill siting', rx: /(?!)/, name: n => n, who: b => b, paren: () => 'Ill. Pollution Control Bd.',
      no: r => r[4], site: 'pcb.illinois.gov', file: "Board's PDF", scan: "This text was read by software from a picture of typed pages and has some misread letters, so check a quotation against the Board's PDF.",
      later: "The Board's shorter orders are on its own site. This page doesn't show what a court did next. House numbers and private telephone numbers are left out." }
  });
  const stateTabs = on => `<div class="seg fr-tabs">${Object.keys(SETS).filter(k => SETS[k].state && !SETS[k].wait).map(k => `<a href="#/code/state-agency/${k}" class="${k === on ? 'on' : ''}">${SETS[k].tab}</a>`).join('')}</div>`;
  let K = SETS.bia, ROOT, R2, HOME;   // the collection being shown
  const got = {};
  const json = url => got[url] || (got[url] = fetch(url).then(r => { if (!r.ok) throw new Error('missing'); return r.json(); }).catch(e => { delete got[url]; throw e; }));
  const index = () => json(`${R2}index.json`);
  const file = v => 'v/' + (K.one ? 'all' : v);
  const data = (I, name) => json(`${R2}${name}.json?d=${I.got}`);
  const day = d => C.fmtDate ? C.fmtDate(d) : d;
  const who = b => K.who(b);
  const bare = id => id.replace(/[a-z]$/, '');   // a letter marks a second decision that starts on the same page
  const cite = (id, given) => { if (given) return given; const [v, p] = bare(id).split('-'); return `${v} ${K.rep} ${p}`; };
  const href = (id, p) => `${ROOT}/${id}${p ? '?p=' + p : ''}`;
  const name = n => K.name(n);
  const away = id => K.other && K.other.rx.test(id) ? K.other : null;   // a decision whose source is not the collection's usual one
  const crumbs = (...x) => [...(K.crumbs || ['<a href="#/code">Statutes</a>', K.state ? '<a href="#/code/state-agency">State agency decisions</a>' : '<a href="#/code/agency">Agency decisions</a>']), ...x].join('<span>/</span>');
  const credit = I => `<p class="attrib">Decisions: <a href="${HOME}" target="_blank" rel="noopener">${esc(K.by)} ↗</a> ${K.state ? '(official state decisions)' : '(public domain)'}, as listed on ${esc(day(I.got))}.${K.also || ''} ${esc(K.later)}</p>`;
  const fail = (head, tabs) => { app.innerHTML = `<div class="fade-in">${head(crumbs(`<span>${K.tab}</span>`), K.title, '')}<section class="section">${tabs(K.id)}<p>That page couldn't be loaded. ${K.from || (K.root ? 'GovInfo' : 'The agency')} has <a href="${HOME}" target="_blank" rel="noopener">its own copies ↗</a>.</p></section></div>`; };

  const cap = s => s[0].toUpperCase() + s.slice(1);
  const later = (t, N) => t.map(([what, id]) => { const n = N[id] || [id, '', '']; return `<li>${esc(cap(what))} by <a href="${href(id)}"><i>${esc(name(n[0]))}</i>, ${esc(cite(id, n[3]))}</a> (${esc(n[1])} ${esc(n[2])})</li>`; }).join('');
  const BAD = /^(overruled|superseded|vacated|reversed|withdrawn|receded|disapproved|abrogated)/;
  function row(r) {
    const [id, n, by, y, , , notes, treat, cited, has] = r, o = away(id), url = o ? o.url(id) : r[5], site = o ? o.site : K.site;
    const all = notes.join(' '), short = all.length > 420 ? all.slice(0, all.lastIndexOf(' ', 400)) + '…' : all;
    const chip = [...new Set(treat.map(t => t[0]))].map(t => `<span class="fr-chip ag-out ${BAD.test(t) && !/in part$/.test(t) ? 'win' : 'mixed'}">${esc(cap(t))}</span>`).join('');
    return `<li class="fr-row"><div class="fr-h"><b class="fr-num">${esc(cite(id, r[13]))}</b><a href="${has ? href(id) : esc(url)}"${has ? '' : ' target="_blank" rel="noopener"'}>${esc(name(n))}${has ? '' : ' ↗'}</a>${chip}</div>
      <div class="fr-meta">${by ? esc(who(by)) + ' · ' : ''}${esc(r[10] ? day(r[10]) : y)}${r[10] && r[4] && r[13] !== 'No. ' + r[4] ? ' · ' + esc(r[4]) : ''}${cited ? ` · cited by ${fmt(cited)} decision${cited === 1 ? '' : 's'} here` : ''}${has ? '' : ` · at ${site}`}</div>${short ? `<p class="ag-dig">${esc(short)}</p>` : ''}</li>`;
  }

  // the first level of a subject is an option of its own when it has parts
  const subjects = (list, on) => {
    const top = [...new Set(list.map(x => x.split(' › ')[0]))], opt = (v, t) => `<option value="${esc(v)}"${v === on ? ' selected' : ''}>${t}</option>`;
    return top.map(t => opt(t, esc(t)) + list.filter(x => x.startsWith(t + ' › ')).map(x => opt(x, '&nbsp;&nbsp;&nbsp;' + esc(x.slice(t.length + 3)))).join('')).join('');
  };
  function viewList(head, tabs, params) {
    index().then(I => {
      const vols = I.vols.slice().sort((a, b) => b[0] - a[0]), q = (params.get('q') || '').trim();
      const sub = I.subjects ? params.get('s') || '' : '';
      const v = +params.get('v') || (q || sub || K.one || K.whole ? 0 : (vols.find(x => x[1] >= (K.state ? 10 : 20)) || vols[0])[0]);
      app.innerHTML = `<div class="fade-in">${head(crumbs(`<span>${K.tab}</span>`), K.title,
          K.intro(fmt(I.total)))}
        <section class="section fr-wrap">${tabs(K.id, I, sub)}
          <form class="code-tools fr-tools" id="agd-f"><select class="input" name="v" aria-label="${K.years ? 'Year' : 'Volume'}"><option value="">${K.years ? 'All years' : 'All volumes'}</option>${vols.map(x => `<option value="${x[0]}"${x[0] === v ? ' selected' : ''}>${K.years ? `${x[0]} (${fmt(x[1])})` : `Volume ${x[0]} (${x[2] === x[3] ? x[2] : x[2] + '–' + x[3]})`}</option>`).join('')}</select>
            ${I.subjects ? `<select class="input" name="s" aria-label="Subject"><option value="">All subjects</option>${subjects(I.subjects, sub)}</select>` : ''}
            <input type="search" class="input" name="q" value="${esc(q)}" placeholder="${esc(K.hint)}" aria-label="Name, citation or words"><button class="btn btn-ghost">Show</button></form>
          <p class="muted-line" id="agd-msg"></p><ul class="fr-list" id="agd-list"><li class="muted-line"><span class="spinner sm"></span> Loading…</li></ul>${credit(I)}</section></div>`;
      const f = document.getElementById('agd-f'), here = location.hash;
      const go = () => { const d = new FormData(f), u = new URLSearchParams(); ['v', 's', 'q'].forEach(k => { const x = (d.get(k) || '').trim(); if (x) u.set(k, x); }); location.hash = ROOT + (u.toString() ? '?' + u : ''); };
      f.addEventListener('submit', e => { e.preventDefault(); go(); });
      f.v.addEventListener('change', go);
      if (f.s) f.s.addEventListener('change', go);
      const msg = document.getElementById('agd-msg'), el = document.getElementById('agd-list');
      const m = K.rx.exec(q);
      if (m && I.all) {
        const want = `${+m[1]} ${K.series(m)} ${+m[3]}`;
        return data(I, 'v/all').then(A => {
          if (location.hash !== here) return;
          const hit = A.filter(r => r[13] === want);
          if (hit.length === 1 && hit[0][9]) { location.replace(href(hit[0][0])); return; }
          el.innerHTML = hit.map(row).join('');
          msg.textContent = hit.length ? `${hit.length} opinion${hit.length === 1 ? ' starts' : 's start'} at ${want}.` : 'No opinion here starts on that page. Check the number, or search for the name.';
        });
      }
      if (m && K.years) {   // the citation is looked up in the list of names; a pin cite falls inside the decision before it
        return data(I, 'names').then(N => {
          if (location.hash !== here) return;
          const rep = K.series ? K.series(m) : /R/i.test(m[2]) ? 'M.S.P.R.' : m[1].length === 4 ? 'MSPB' : 'M.S.P.B.', page = c => { const x = c && c.startsWith(`${+m[1]} ${rep} `) ? +c.slice(c.lastIndexOf(' ') + 1) : 0; return x <= +m[3] ? x : 0; };
          const hit = Object.entries(N).map(([id, n]) => [Math.max(page(n[3]), page(n[4])), id]).filter(x => x[0]).sort((a, b) => b[0] - a[0])[0];
          if (hit && (rep !== 'MSPB' && !K.exact || hit[0] === +m[3])) location.replace(href(hit[1]));
          else { el.innerHTML = ''; msg.textContent = 'No decision here has that citation. Check the number, or search for the name.'; }
        });
      }
      const want = m ? vols.filter(x => x[0] === +m[1]) : v ? vols.filter(x => x[0] === v) : vols;
      return Promise.all(I.all && !v ? [data(I, 'v/all')] : K.one ? [data(I, file())] : want.map(x => data(I, file(x[0])))).then(L => {
        if (location.hash !== here) return;
        let rows = L.flat(), pin = '';
        if (K.one || sub) rows = rows.filter(r => (!v || r[3] === v) && (!sub || r[14].some(x => x === sub || x.startsWith(sub + ' › '))));
        if (m) {   // a pin cite falls inside the decision that starts at or before it
          const p = +m[2], at = rows.filter(r => +bare(r[0]).split('-')[1] <= p), last = at.length && bare(at[at.length - 1][0]);
          rows = at.filter(r => bare(r[0]) === last);
          if (rows.length === 1 && rows[0][9]) { const st = +last.split('-')[1]; location.replace(href(rows[0][0], p > st ? p : '')); return; }
          pin = rows.length ? `The decision${rows.length === 1 ? '' : 's'} at ${m[1]} ${K.rep} ${m[2]}.` : '';
        } else if (q) {
          const w = q.toLowerCase().replace(/^(matter of|in re)\s+/, '').split(/\s+/).filter(Boolean);
          const score = r => { const n = r[1].toLowerCase(); return w.every(x => n.includes(x)) ? 2 : w.every(x => (n + ' ' + (r[13] || '') + ' ' + r[6].join(' ') + ' ' + r[4] + ' ' + r[2] + ' ' + (r[11] || '')).toLowerCase().includes(x)) ? 1 : 0; };
          rows = rows.map(r => [score(r), r]).filter(x => x[0]).sort((a, b) => b[0] - a[0] || b[1][3] - a[1][3]).map(x => x[1]);
        } else rows = K.years && !K.one ? rows.slice().sort((a, b) => b[10].localeCompare(a[10])) : rows.slice().reverse();
        msg.textContent = pin || (rows.length ? `${fmt(rows.length)} decision${rows.length === 1 ? '' : 's'}${q ? ' matching, names first' : sub && !v ? ' on this subject, latest first' : v ? `${K.years ? ' in' : ' in volume'} ${v}, latest first` : ', latest first'}.` : 'Nothing matches. Try fewer words or another ' + (K.years ? 'year.' : 'volume.'));
        let n = 60;
        const draw = () => {
          el.innerHTML = rows.slice(0, n).map(row).join('') + (n < rows.length ? `<li><button class="btn btn-ghost" id="agd-more">Show ${fmt(Math.min(60, rows.length - n))} more</button></li>` : '');
          const b = document.getElementById('agd-more');
          if (b) b.addEventListener('click', () => { n += 60; draw(); });
        };
        draw();
      });
    }).catch(() => fail(head, tabs));
  }

  function target(t) {
    const x = t.slice(2), p = x.split('/').map(encodeURIComponent);
    return t[0] === 'n' ? href(x) : t[0] === 'u' ? '#/case/' + p.join('/') : t[0] === 'c' ? '#/code/' + p.join('/') : `#/code/cfr/${p[0]}/${p[1]}?s=${p[2]}`;
  }
  const say = ps => ps.map(p => typeof p === 'string' ? esc(p) : p[0] === 'i' ? `<i>${esc(p[1])}</i>` : `<a href="${esc(target(p[0]))}">${esc(p[1])}</a>`).join('');
  function body(items) {
    const out = []; let rows = [];
    const flush = () => { if (rows.length) out.push(`<div class="agd-sides">${rows.map(r => `<span>${esc(r[0])}</span><span>${esc(r[1])}</span>`).join('')}</div>`); rows = []; };
    for (const x of items) {
      if (x[0] === 'row') { rows.push(x[1]); continue; }
      flush();
      out.push(x[0] === 'h' ? `<p class="usc-b agd-h">${say(x[1])}</p>`
        : `<p class="usc-b${x[3] ? ' sr-d1' : ''}">${x[2] ? `<span class="agd-pg" id="p-${x[2]}" title="Text on printed page ${x[2]}">[${x[2]}]</span> ` : ''}${say(x[1])}</p>`);
    }
    flush();
    return out.join('');
  }
  function viewOne(id, params, head, tabs) {
    // the list a decision is in: its number starts with the year, except where `dated` says the list of names has it
    index().then(I => (K.dated ? data(I, 'names').then(N => N[id][2]) : Promise.resolve(id.split('-')[0]))
      .then(vol => Promise.all([data(I, file(vol)), I.all ? 0 : data(I, 'names'), vol])).then(([V, all, vol]) => {
      const at = V.findIndex(r => r[0] === id);
      if (at < 0) throw new Error('missing');
      const r = V[at], [, n, by, y, , , notes, treat, , has] = r, no = K.no(r), o = away(id), url = o ? o.url(id) : r[5], prev = V[at - 1], next = V[at + 1];
      return (has ? data(I, 'tx/' + id) : Promise.resolve({ p: [], f: [], cites: [], by: [], scan: 0 })).then(T => {
        const N = all || T.n || {};
        const li = x => { const k = N[x] || [x, '', '']; return `<li><a href="${href(x)}"><b>${esc(cite(x, k[3]))}</b> <span>${esc(name(k[0]))}</span></a><em>${esc(k[1])} ${esc(/^\d+-/.test(k[2]) ? day(k[2]) : k[2])}</em></li>`; };
        const list = (label, ids) => ids.length ? `<details class="code-node"><summary><span class="h">${label}</span><em>${fmt(ids.length)}</em></summary><div class="code-kids"><ul class="code-leaves">${ids.map(li).join('')}</ul></div></details>` : '';
        app.innerHTML = `<div class="fade-in code-sec">${head(crumbs(`<a href="${ROOT}">${K.tab}</a>`, `<a href="${ROOT}?v=${K.one ? y : vol}">${K.years ? '' : 'Volume '}${esc(K.one ? y : vol)}</a>`, `<span>${esc(cite(id, r[13]))}</span>`),
            `<span class="code-cite">${esc(cite(id, r[13]))} (${esc(K.paren(r))})</span>${esc(name(n))}`, '')}
          <section class="section" style="padding-top:20px">
            <p class="muted-line"><span>${by ? esc(who(by)) + ' · ' : ''}${esc(r[10] ? day(r[10]) : y)}${no ? ` · ${esc(no)}` : ''} · <a href="${esc(url)}" target="_blank" rel="noopener">${o ? o.file : K.file} ↗</a>${r[12] ? ` · <a href="${esc(r[12])}" target="_blank" rel="noopener">Digest ↗</a>` : ''}</span></p>
            ${treat.some(t => t[1]) ? `<div class="agd-later"><b>Later treatment</b><ul>${later(treat, N)}</ul></div>` : ''}
            ${T.ap && T.ap.length ? `<div class="agd-later"><b>${K.up || 'Appeals in this case'}</b><ul>${T.ap.map(x => `<li><a href="${esc(x[0])}"><i>${esc(x[1])}</i>${x[2] ? ', ' + esc(x[2]) : ''}</a> (${K.up || x[0].startsWith('#/case/') ? '' : 'Fed. Cir. '}${esc(day(x[3]))})${x[4] ? ': ' + esc(x[4].toLowerCase()) : ''}</li>`).join('')}</ul></div>` : ''}
            ${T.later && T.later.length ? `<div class="agd-later"><b>${K.past || 'Court review'}</b><ul>${T.later.map(x => `<li>${esc(x)}</li>`).join('')}</ul></div>` : ''}
            ${r[14] || K.rep !== 'E.A.D.' && !K.state ? '' : `<p class="muted-line"><span>${esc(notes[0] || '')}</span></p>${K.state && notes[1] ? `<p class="ag-dig agd-note" style="margin-bottom:14px"><b>${K.sum || "Board's summary"}:</b> ${esc(notes[1])}</p>` : ''}`}
            ${T.scan === 4 ? '<p class="muted-line"><span>This text comes from a scan of the printed reports and can have misread letters. Check a quotation against the printed volume.</span></p>' : T.scan === 3 ? `<p class="muted-line"><span>${K.scan}</span></p>` : T.scan ? `<p class="muted-line"><span>${T.scan === 2 ? 'The paragraph breaks here are not the original ones, and older decisions have some misread letters.' : 'This text was read by software from a scan of the printed page and has some misread letters.'} Quote from the official PDF.</span></p>` : ''}
            <div id="agd-courts" hidden></div>${T.same && T.same.length ? list('Other opinions in this case', T.same) : ''}${list('Decisions that cite this one', T.by.slice().reverse())}${list('Decisions this one cites', T.cites)}
            ${r[14] ? `${r[14].length ? `<p class="muted-line"><span>${r[14].map(x => `<a href="${ROOT}?s=${encodeURIComponent(x)}">${esc(x)}</a>`).join(' · ')}</span></p>` : ''}${has ? notes.map(x => `<p class="ag-dig agd-note">${esc(x)}</p>`).join('') : ''}` : ''}
            <div class="usc-text">${has ? body(T.p) : `${notes.map(x => `<p class="usc-b">${esc(x)}</p>`).join('')}<p class="usc-b"><a href="${esc(url)}" target="_blank" rel="noopener">Read the full decision at ${o ? o.site : K.site} ↗</a></p>`}
            ${T.f.length ? `<h2 class="cfr-sub">Footnotes</h2>${T.f.map(x => `<p class="usc-b sr-note">${say(x)}</p>`).join('')}` : ''}</div>
            <div class="code-pager">${prev ? `<a class="btn btn-ghost" href="${href(prev[0])}">← ${esc(cite(prev[0], prev[13]))}</a>` : '<span></span>'}${next ? `<a class="btn btn-ghost" href="${href(next[0])}">${esc(cite(next[0], next[13]))}</a>` : '<span></span>'}</div>
            ${credit(I)}</section></div>`;
        C.loadScriptOnce(window.lcUrl('app-admin-search.js')).then(() => window.LexAdmin.mount(document.getElementById('agd-courts'), `ag/${K.id}/${id}`)).catch(() => {});
        const p = +params.get('p');
        if (p) {
          const h = [...app.querySelectorAll('.agd-pg')].filter(x => +x.id.slice(2) <= p).pop();
          if (h) { const off = (document.querySelector('header') || {}).offsetHeight || 0; window.scrollTo(0, h.getBoundingClientRect().top + window.scrollY - off - 12); h.parentNode.classList.add('hit'); }
        }
      });
    })).catch(() => fail(head, tabs));
  }
  window.LexAgencyText = (set, seg, params, head, tabs) => {
    K = SETS[set]; K.id = set;
    ROOT = K.root || (K.state ? '#/code/state-agency/' : '#/code/agency/') + set; R2 = K.r2 || `https://opinions.lexconstitutio.com/agency/${set}/`; HOME = K.home;
    if (K.state) tabs = stateTabs;
    const id = (seg[K.root ? 1 : 3] || '').split('?')[0];
    if (id) viewOne(id, params, head, tabs); else viewList(head, tabs, params);
  };
  // a court's page under Cases: everything, or one subject alone (takings; constitutional questions)
  const courtPage = (set, only, label, count) => (seg, params) => window.LexAgencyText(set, seg, params,
    (c, title, blurb) => `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span>${c}</div>${C.courtSwitch(set)}<h1>${title}</h1>${blurb ? `<p>${blurb}</p>` : ''}</div>`,
    (id, I, sub) => I ? `<div class="seg fr-tabs"><a href="${ROOT}" class="${sub.startsWith(only) ? '' : 'on'}">All cases</a><a href="${ROOT}?s=${only}" class="${sub.startsWith(only) ? 'on' : ''}">${label} (${fmt(I[count])})</a></div>` : '');
  window.LexFederalClaims = courtPage('claims', 'Takings', 'Takings', 'takings');
  window.LexMilitary = courtPage('military', 'Constitution', 'Constitutional questions', 'constitution');
  window.LexTrade = courtPage('trade', 'Constitution', 'Constitutional questions', 'constitution');
  window.LexFisa = courtPage('fisa', 'Constitution', 'Constitutional questions', 'constitution');
})();
