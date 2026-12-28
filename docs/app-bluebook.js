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
  const OLDER = new Set(GIVEN);      // names that mark a person even alone; the rest are also names of firms ("Curtis, Collins & Holbrook Co.")
  ('Abdul Abel Adan Adel Adetokunbo Adolfo Adrian Agustin Ahmad Ahmed Akeem Alan Alberto Aldo Alejandro Alex Alexis Alfonso Alfonzo Alfredo Alicia Allan Allison Alma '
    + 'Alphonso Alton Alvaro Alvin Amador Amanda Amber Amy Ana Andre Andrea Andres Andy Angela Angelica Angelo Annette Antoine Antonio Antwain Antwan Antwon Armando Arnold '
    + 'Arturo Ashlee Ashley Aubrey Augustine Aurelio Avery Beleal Ben Benito Bennie Benny Bert Beth Beverly Billie Billy Blaine Bob Bobbie Bobby Bonnie Booker Brad Bradley '
    + 'Brandi Brandon Brandy Brenda Brent Bret Brett Brian Bridget Brittany Broderick Brooke Bruce Bryan Bryce Bryon Byron Calvin Cameron Candace Carey Carla Carlos Carlton '
    + 'Carmen Carol Carole Carolina Carolyn Carrie Casey Cassandra Cathy Cecil Cecilio Cedric Cedrick Cesar Chad Chadrick Chadwick Chaka Charlie Chelsea Cheryl Chris '
    + 'Christi Christina Christy Claude Claudia Claudio Clifford Clifton Clyde Cody Colin Colleen Collin Colton Connie Constance Cordell Cordero Corey Cornelius Cortez Cory '
    + 'Courtney Craig Crispin Cristian Cristobal Curtis Cynthia Damian Damien Damion Damon Dan Dana Dane Danielle Danny Dante Daren Darin Darius Darnell Darrell Darren '
    + 'Darrian Darrick Darrin Darron Darryl Daryl Davon Dawn Deandre Deangelo Deborah Debra Delbert Delfino Demarcus Demario Demetrius Denise Deon Deonte Derek Derrick '
    + 'Deshawn Desiree Desmond Devin Devon Dewayne Dewey Dexter Diana Dion Domingo Dominic Dominick Dominique Don Donavan Donna Donnell Donnie Donny Donovan Donte Dorian '
    + 'Doris Douglas Doyle Drew Duane Dustin Dwayne Dwight Dylan Earl Earnest Eddie Eddy Edith Eduardo Efrain Efren Eileen Elbert Ellie Elliot Elliott Elmer Eloy Emanuel '
    + 'Emilio Emmanuel Emmett Enrique Erasmo Eric Erica Erick Erik Erin Ervin Esteban Ethan Eugenio Evan Evelyn Everett Ezekiel Fabian Farhad Faustino Felicia Felipe Felix '
    + 'Fernando Florencio Frances Francisco Frankie Fred Freddie Freddy Fredrick Gail Gary Genaro Gene Geoffrey Gerald Geraldine Gerard Gerardo Germaine Ghassan Gilberto '
    + 'Gladys Glen Glenda Glenn Gloria Gonzalo Gordon Grady Greg Gregg Gregorio Gregory Gretchen Guillermo Gustavo Gwendolyn Hassan Heath Heather Hector Heriberto Herman '
    + 'Hernando Homer Hubert Hugo Humberto Ian Ibrahim Ignacio Irene Irma Irvin Ismael Jack Jackie Jacqueline Jacquelyn Jacques Jaime Jake Jamaal Jamal Jamar Jamel Jamie '
    + 'Janet Janice Jared Jaron Jarrod Jarvis Jason Jasper Javier Jay Jeanne Jeannette Jeff Jeffery Jeffrey Jennifer Jerald Jeremiah Jeremy Jermaine Jermel Jerod Jerome '
    + 'Jerrell Jerrod Jerry Jessica Jessie Jesus Jill Jim Jimmie Jimmy Joan Joann Joanne Joaquin Jocelyn Jody Joe Joel Joey Johnathan Johnathon Johnnie Johnny Jon Jonas '
    + 'Jonathon Jorge Jose Josue Joyce Juan Judith Judy Julian Julie Julio Julius Justin Kareem Karen Karl Katherine Kathleen Kathryn Kathy Katrina Kayla Keenan Keith '
    + 'Kelvin Kendrick Kenny Kenyon Kerry Kevin Khaled Khalid Khalil Kimberley Kimberly Kirk Kody Kristen Kristin Kristine Kristopher Kurt Kwame Kyle Lacey Lajuan Lamont '
    + 'Larry Lashawn Latroy Laura Lauren Lauro Lavelle Lazaro Leland Leo Leon Leonard Leonardo Leonel Leonor Leopoldo Leroy Leslie Leticia Lillian Linda Lindsey Lionel Lisa '
    + 'Lloyd Lois Lonnie Lonzell Loren Lorenzo Lori Louise Lovell Lucas Luis Luke Lynn Malcolm Malik Manuel Marc Marcel Marcelino Marcos Marcus Margarito Mariano Marie '
    + 'Marilyn Mario Marjorie Mark Markus Marlo Marlon Marquis Marquise Marsha Martin Marty Marvin Maureen Maurice Mauricio Max Megan Melissa Melvin Micah Michelle Mickey '
    + 'Miguel Mike Milton Miranda Misty Mitchell Mohamed Mohammad Mohammed Moises Monica Monique Montez Monty Muhammad Nadia Napoleon Natalie Natasha Neal Neil Nestor '
    + 'Nicholas Nickolas Nicolas Nicole Nigel Noe Noel Nolan Nora Norma Norman Obed Odell Olivia Ollie Omar Orlando Oscar Oswaldo Otis Owen Pablo Paige Pamela Patricia '
    + 'Patricio Paula Pedro Peggy Percy Phillip Phyllis Pierre Quentin Quincy Quinn Quintin Quinton Rachel Rafael Raheem Ramiro Ramiz Ramon Randal Randall Randolph Randy '
    + 'Raphael Rashad Rashawn Raul Raylin Raymundo Rebecca Reggie Regina Reginald Rene Renee Reynaldo Rhonda Ricardo Ricco Rickey Rickie Ricky Rico Rita Robbie Robby '
    + 'Roberta Roberto Robin Rod Roderick Rodney Rodolfo Rodrick Rodrigo Rogelio Roland Rolando Ron Ronald Ronnie Roosevelt Rory Rosa Rosalie Rosemary Roxanne Roy Ruben '
    + 'Rudolph Rudy Russell Ruth Ryan Sally Salvatore Sam Samantha Sammie Sammy Sandra Sara Saul Scott Sean Sebastian Sedrick Sergio Shane Shannon Sharon Shaun Shawn Sheila '
    + 'Shelton Sheryl Shirley Sonny Stacey Stacy Stanley Stephanie Stephon Steve Steven Stevie Stuart Sue Suzanne Syed Sylvester Sylvia Tamara Tammy Tanner Tanya Tara Ted '
    + 'Teddy Telly Terence Teresa Terrance Terrell Terrence Terri Terry Theodora Theresa Tiffany Tim Timmy Tina Toby Todd Tom Tomas Tommie Tommy Toni Tony Tonya Torrance '
    + 'Tracey Tracie Tracy Travis Tremaine Tremayne Trevon Trevor Tristan Troy Tyler Tyree Tyrell Tyrone Valentino Vanessa Veronica Vicente Vicki Vickie Victor Victoria '
    + 'Vincent Vincente Virgil Vivian Wendell Wendy Wesley Whitney Wilbert Willie Wilma Woodrow Xavier Yolanda Yvette Yvonne Zachary Zackery '
    + 'Norberto Ciro Raymon Narciso Maximino Alonso Arnulfo Baltazar Bernardo Camilo Edgardo Eleazar Eliseo Evaristo Everardo Federico Florentino Fausto Flavio Hilario Homero Isidro '
    + 'Leobardo Librado Lino Luciano Macario Marcelo Modesto Octavio Osvaldo Pascual Porfirio Refugio Rigoberto Rosendo Silvestre Severo Teodoro Ubaldo Ulises Uriel Valentin Victoriano Wilfredo Alejandra Adriana Blanca').split(' ').forEach(x => GIVEN.add(x));
  // where a second surname is usual: "Francisco Perez Arcos" -> "Perez Arcos"
  const TWO = new Set('Adan Agustin Alberto Alejandro Alfonso Alfredo Alvaro Andres Armando Arturo Aurelio Benito Carlos Cesar Cristobal Diego Domingo Eduardo Efrain Efren Emilio Enrique Ernesto Esteban Felipe Fernando Francisco Gerardo Gilberto Gonzalo Gregorio Guillermo Gustavo Hector Heriberto Humberto Ignacio Ismael Jaime Javier Jesus Joaquin Jorge Jose Josue Juan Julio Leonel Lorenzo Luis Manuel Marcos Mauricio Miguel Pablo Pedro Rafael Ramiro Ramon Raul Reynaldo Ricardo Roberto Rodolfo Rodrigo Rogelio Rolando Ruben Saul Sergio Tomas Vicente'.split(' '));
  const PARTICLE = /^(?:De|Del|De[Ll]a|La|Las|Los|Le|Van|Von|Vander|Der|Den|Di|Du|El|San|St\.|Ter|[A-Z]\w+-De)$/;
  // last words of a business that begins with someone's name: "Sara Lee Bakery Group", "Jimmy Swaggart Ministries"
  const TRADE = /^(?:Bookstores?|Books|Stores?|Airlines?|Materials|Properties|Excavating|Lines|Foods?|Logging|Realty|Farms?|Homes?|Group|Printing|Trucking|Candies|Partners|Partnership|Companies|Trading|Trust|USA|Sons|Ministries|Autoplex|Towing|Apartments|Hotels?|Builders|Theatre|Energy|Works|Club|Publishers|Publications|Preschool|Clinic|Project|Hyundai|Chevrolet|Toyota|Motors|Products|Systems|Services|Enterprises|Estates?|Industries|Records|Entertainment|Productions|Studios?|Stations?|Center|Restaurant|Construction|Contractors?|Electric|Oil|Family|Children|Heirs|Museum|Academy|Institute|Library|Hijos|Trustees|Executors|Administrators|Parkway|Borough|Boro|County|City|Township|Village|Associates|Realtors|Winery|Vineyards|Ranch|Dairy|Marina|Market|Markets|Pharmacy|Jewelers|Furniture|Shipping|Transport|Transportation|Leasing|Investments?|Holdings|Development|Developers|Fund|Clothing|Fashions?)$/;
  /* the surname of someone named in full, '' when the words may not be a person's name */
  function surname(toks) {
    toks = toks.filter((t, i) => !(i && /^(?:Jr\.?|Sr\.?|Junior|Senior|II|III|IV),?$/.test(t)));
    if (toks.length > 1) toks[toks.length - 1] = toks[toks.length - 1].replace(/,$/, '');
    if (toks.some((t, i) => i < toks.length - 1 && /,$/.test(t))) return '';
    const n = toks.length, end = toks[n - 1];
    if (n < 2 || n > 5 || !(GIVEN.has(toks[0]) || /^[A-Z][a-z]+$/.test(toks[0]) && /^[A-Z]\.$/.test(toks[1]) && n > 2) || !toks.every(t => /^[A-Z]/.test(t)) || TRADE.test(end) || n === 2 && end === 'Canning' || !/^[A-Z][\w'’-]*[A-Za-z]$/.test(end) || /^[A-Z]{1,3}$/.test(end)) return '';
    const at = toks.findIndex((t, i) => i && i < n - 1 && PARTICLE.test(t));
    if (at > 0 && !(toks[at] === 'St.' && at < n - 2)) return toks.slice(at).join(' ');
    let i = 1;
    while (i < n - 1 && (GIVEN.has(toks[i]) || toks[i] === 'Angel' || /^[A-Z]\.?$/.test(toks[i]))) i++;
    return i === n - 2 && TWO.has(toks[0]) && !end.includes('-') ? toks.slice(i).join(' ') : end;
  }
  const BIZ = /\b(Co\.|Cos\.|Corp\.|Inc\.|Ltd\.|R\.R\.|Ry\.|Bros\.|Ass'n|Bank|Ins\.|Mfg\.|LLC|L\.L\.C\.|L\.P\.|PLC|N\.A\.)/;
  const KEEP_AFTER_COMMA = /^(Inc\.?|Ltd\.?|LLC|L\.L\.C\.|L\.P\.|LLP|L\.L\.P\.|N\.A\.|P\.C\.|PLC|S\.A\.|A\.G\.|Co\.|Corp\.)$/;
  const ROLE = /\s*,?\s*(?:et\.? al\.?|et ux\.?|(?:and|&) (?:others|another)|etc\.?)\s*$/i;
  // a comma chunk that describes the party rather than naming it: "Williams, as Receiver ...", "Adams v. Russell, Warden"
  const DESCR = /^(?:[a-z]|et al|etc\b|Jr\.?$|Sr\.?$|No\.?\s*\d)|\b(?:Appell(?:ant|ee)s?|Petitioners?|Respondents?|Plaintiffs?|Defendants?|Claimants?|Intervenors?|Sheriff|Collector|Warden|Treasur\w+|Auditor|Attorney|Secretary|Governor|Judge|Marshal|Commissioners?|Executors?|Executrix|Administrat(?:ors?|rix)|Assignees?|Trustees?|Receivers?|Guardian|Next Friend|Mayor|Superintendent|Director|Comptroller|Postmaster|Clerk|Prosecutor|Solicitor|Officer|Agent|Survivors?|Heirs?|Widow|Minor|Infant|Partners?|Doing Business|Bankrupt|Others|Another)\b/;

  const words = (s, map) => s.replace(/\b[A-Z][A-Za-z]+\b/g, w => {
    if (map[w]) return map[w];
    if (/s$/.test(w) && map[w.slice(0, -1)] && !/s\.?$/.test(map[w.slice(0, -1)])) { const a = map[w.slice(0, -1)]; return /\.$/.test(a) ? a.slice(0, -1) + 's.' : a + 's'; }
    return w;
  });
  const titleCase = s => /[a-z]/.test(s) ? s : s.toLowerCase().replace(/\b[a-z]/g, c => c.toUpperCase());

  function party(p, inVersus) {
    p = p.trim().replace(/,?\s+(?:[afn]\.?[\/ ]?k\.?[\/ ]?a\.?|d\.?[\/ ]?b\.?[\/ ]?a\.?|also known as|doing business as)\s.*$/i, '');
    // keep only the first chunk; corporate suffixes after a comma stay ("Servotronics, Inc."), and "Local 167, Int'l Bhd. ..."
    const parts = p.split(/\s*,\s*/);
    let out = parts[0];
    const person = s => { const w = s.split(/\s+/); return OLDER.has(w[0]) || w.length > 1 && w.length < 5 && GIVEN.has(w[0]) && !/&|\band\b|\b(?:Co|Corp|Company|Railroad|Railway)\b/.test(s); };
    for (let i = 1; i < parts.length; i++) {
      if (KEEP_AFTER_COMMA.test(parts[i])) { out += ', ' + parts[i]; continue; }
      // a name with commas in it ("Atchison, Topeka & Santa Fe Railway Co.") goes on; descriptions and further people stop it
      if (!parts[i] || /^(?:II|III|IV|Individually|Appts?\.?|Plffs?\. .*|M\.? ?D\.?|D\.? ?O\.?|D\.D\.S\.?|Ph\.? ?D\.?|R\.N\.?|Esq\.?)$/.test(parts[i]) || DESCR.test(parts[i]) || person(parts[0]) || person(parts[i])) break;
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
    if (!BIZ.test(p) && !toks.some(t => T6[t] || T10[t])) p = surname(toks) || p;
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
    if (/^[A-Z][a-z]+-[A-Z][a-z]+$/.test(p)) return p;      // "Bell-Washington"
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

  /* own: the state whose court decided the case; its own state, people or commonwealth is then only "State" (rule 10.2.1(f)) */
  // full: courts of appeals decisions since 2010, listed with defendants' full names, however rare the first name ("Hamza Kolsuz")
  function caseName(raw, own, full) {
    let n = titleCase(String(raw || '').replace(/\s*\((?:\d+|mem\. ?dec\.|mem\.|NFP|per curiam|(?:not |un)?(?:for )?publi[^)]*)\)$/i, '').trim());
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
    const gov = x => { const g = own && /^(?:the )?(State|People|Commonwealth) of (?:the )?(?:State of )?(.+?)(?:,.*)?$/i.exec(x); return g && g[2].toLowerCase() === own.toLowerCase() ? g[1][0].toUpperCase() + g[1].slice(1).toLowerCase() : ''; };
    // "United States ex rel. Smith" keeps its relator
    const side = x => { const rel = /^(.*?),? ex rel\. (.*)$/.exec(x); return rel ? `${gov(rel[1]) || party(rel[1], true)} ex rel. ${party(rel[2], true)}` : gov(x) || party(x, true); };
    const a = side(m[1]);
    let b = side(m[2]);
    if (full && a === 'United States') {
      const w = /^([A-Z][a-z]+) ([A-Z][\w'’-]*[a-z])$/.exec(b);
      if (w && !PARTICLE.test(w[1]) && !TWO.has(w[1]) && !/(?:ez|^(?:White|Red|Black|Sun|Gas|Sealed|Al|Real|Under))$/.test(w[1]) && !TRADE.test(w[2]) && ![w[1], w[2]].some(t => T6[t]) && !T10[b]) b = w[2];
    }
    return `${a} v. ${b}`;
  }

  // nominative reporters for 1-90 U.S.
  const NOMINATIVE = [[4, 0, 'Dall.'], [13, 4, 'Cranch'], [25, 13, 'Wheat.'], [41, 25, 'Pet.'], [65, 41, 'How.'], [67, 65, 'Black'], [90, 67, 'Wall.']];
  // state: any reporter of a state decision ("475 S.W.3d 784", "12 Cal. 4th 5"); otherwise only the reporters known here
  function reporter(cite, state) {
    const m = /^(\d+) (U\.S\.|S\. ?Ct\.|L\. ?Ed\. ?2d|F\.(?: ?\dd| ?4th)?|F\. App'x|F\. Supp\.(?: ?\dd)?|U\.S\. App\. D\.C\.|Ill\.(?: 2d)?|Mass\.|N\.H\.|Vt\.|N\.J\.|Va\.|Ga\.|S\.C\.|Del\.|N\.E\.(?: ?[23]d)?|A\.(?: ?[23]d)?|S\.E\.(?: ?2d)?) (\d+)$/.exec(String(cite || '').trim());
    const own = !m && state && /^(\d{1,4}) ([A-Z][A-Za-z.' ]*?(?: ?\d(?:d|th))?) (\d+)$/.exec(String(cite || '').trim());
    if (own) return { lead: `${own[1]} ${own[2]}`, page: own[3], rep: own[2] };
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
     own: the state, for a state court's decision. court: '' for the Supreme Court, else the Bluebook court ("9th Cir."). docket is the bare number ("23-719"). */
  const yearOf = o => +(o.year || String(o.date || '').slice(0, 4)) || 0;
  function build(o) {
    const name = caseName(o.name, o.own, / Cir\.$/.test(o.court || '') && yearOf(o) >= 2010);
    if (!name) return null;
    const r = reporter(o.cite, o.own);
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
