"""Read the U.S. Code's source credits and notes as data: which law each section comes from, which laws added and amended
it, and which laws a short-title note names. Used by scripts/build_acts.py (PLANS/duet-statutory-research.md).

Everything here works on the Law Revision Counsel's own text (USLM XML, as build_uscode.py stores it in the text shards):
nothing is guessed from outside sources. A source credit reads, for example,

  (Pub. L. 92–318, title IX, §901, June 23, 1972, 86 Stat. 373; Pub. L. 93–568, §3(a), Dec. 31, 1974, 88 Stat. 1862.)
  (June 19, 1934, ch. 652, title II, §230, as added Pub. L. 104–104, title V, §509, Feb. 8, 1996, 110 Stat. 137; amended
   Pub. L. 105–277, div. C, title XIV, §1404(a), Oct. 21, 1998, 112 Stat. 2681–739.)
  (R.S. §1979; Pub. L. 96–170, §1, Dec. 29, 1979, 93 Stat. 1284.)

The first entry names the act the section belongs to (the "base" act, with its title and section numbers: title IX,
§901 of Pub. L. 92–318) and, after "as added", the law that put it there. Every later entry is a law that changed it.

Law ids (used in page addresses, #/act/<id>):
  pl-92-318            Pub. L. 92–318 (public laws are numbered by Congress from the 85th, 1957)
  1946-06-11-ch324     Act of June 11, 1946, ch. 324 (older laws: date and chapter, as the Code cites them)
  res-1933-06-05-10    a joint resolution cited by number ("June 5, 1933, No. 10")
  rs                   the Revised Statutes of 1874 (its sections are the act's sections: R.S. §1979)
The legislative history files of build_leg_history.py use '92-318', '1946-06-11 ch. 324' and 'R.S. §1979';
leg_key() converts.
"""
import html
import re

MON = {'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4, 'May': 5, 'June': 6, 'July': 7, 'Aug': 8, 'Sept': 9, 'Oct': 10,
       'Nov': 11, 'Dec': 12, 'Sep': 9, 'Jun': 6, 'Jul': 7}
DATE = r'(Jan|Feb|Mar|Apr|May|June|July|Aug|Sept|Oct|Nov|Dec)\.?\s+(\d{1,2}),\s+(\d{4})'
DATE_RE = re.compile(DATE)
PL_RE = re.compile(r'Pub\.\s*L\.\s*(\d{1,3})[–‑-](\d{1,4})')
CH_RE = re.compile(DATE + r',\s+ch\.\s*(\d+[A-Za-z]?)')
RES_RE = re.compile(DATE + r',\s+No\.\s*(\d+)')
RS_RE = re.compile(r'R\.\s?S\.\s*§+\s*(\d+[A-Za-z]*(?:[–-]\d+[A-Za-z]*)?)')
STAT_RE = re.compile(r'(\d+[A-Z]?)\s+Stat\.\s+(\d+[A-Z]?)(?:[–‑-](\d+))?')
LAW_RE = re.compile('|'.join(['(?P<pl>' + PL_RE.pattern + ')', '(?P<ch>' + CH_RE.pattern + ')',
                              '(?P<res>' + RES_RE.pattern + ')', '(?P<rs>' + RS_RE.pattern + ')']))
PART_RE = re.compile(r'\b(div\.\s*[A-Z]{1,3}|title\s+[IVXLC]+[A-Z]?(?:-[A-Z])?|subtitle\s+[A-Z]{1,2}(?:-\d+)?|part\s+[A-Z0-9]{1,3}'
                     r'|subpart\s+[A-Z0-9]{1,3}|ch\.\s*\d+[A-Z]?|chapter\s+\d+[A-Z]?)(?![\w])')
SEC_RE = re.compile(r'(?<!formerly )§§?\s*(\d+[A-Za-z]*(?:[–‑.-]\d+[A-Za-z]*)*(?:\[\d+\])?(?:\([0-9A-Za-z]{1,6}\))*)')
RANK = {'div': 0, 'title': 1, 'subtitle': 2, 'ch': 3, 'chapter': 3, 'part': 4, 'subpart': 5}


def plain(s):
    """Source credit or note HTML -> plain text with ordinary spaces."""
    s = html.unescape(re.sub(r'<[^>]+>', '', s or ''))
    return re.sub(r'[\u202f\u00a0\u2009]', ' ', s)


def iso(mon, d, y):
    return '%04d-%02d-%02d' % (int(y), MON[mon.rstrip('.')], int(d))


def congress_of(date):
    """Congress sitting on an ISO date (from 1789: two-year terms starting March 4, from 1935 January 3)."""
    if not date:
        return None
    y, m, d = int(date[:4]), int(date[5:7]), int(date[8:10])
    if y > 1935 or (y == 1935 and (m, d) >= (1, 3)):
        start = y if y % 2 == 1 and (m, d) >= (1, 3) else (y - 1 if y % 2 == 0 else y - 2)
        return 74 + (start - 1935) // 2
    start = y if y % 2 == 1 and (m, d) >= (3, 4) else (y - 1 if y % 2 == 0 else y - 2)
    return 1 + (start - 1789) // 2


def law_of(m):
    """A LAW_RE match -> (law id, label, date)."""
    if m.group('pl'):
        g = PL_RE.match(m.group('pl'))
        return 'pl-%s-%s' % (g.group(1), g.group(2)), 'Pub. L. %s–%s' % (g.group(1), g.group(2)), ''
    if m.group('ch'):
        g = CH_RE.match(m.group('ch'))
        dt = iso(g.group(1), g.group(2), g.group(3))
        return '%s-ch%s' % (dt, g.group(4).lower()), 'Act of %s %s, %s, ch. %s' % (g.group(1).rstrip('.') + ('.' if g.group(1) not in ('May', 'June', 'July') else ''), g.group(2), g.group(3), g.group(4)), dt
    if m.group('res'):
        g = RES_RE.match(m.group('res'))
        dt = iso(g.group(1), g.group(2), g.group(3))
        return 'res-%s-%s' % (dt, g.group(4)), 'Joint Res. of %s %s, %s, No. %s' % (g.group(1), g.group(2), g.group(3), g.group(4)), dt
    g = RS_RE.match(m.group('rs'))
    return 'rs', 'Revised Statutes', '1874-06-22'


def leg_key(law):
    """Law id -> the key build_leg_history.py uses ('92-318', '1946-06-11 ch. 324')."""
    m = re.match(r'pl-(\d+)-(\d+)$', law)
    if m:
        return '%s-%s' % m.groups()
    m = re.match(r'(\d{4}-\d\d-\d\d)-ch(\w+)$', law)
    if m:
        return '%s ch. %s' % (m.group(1), m.group(2).upper() if not m.group(2).isdigit() else m.group(2))
    return None


def parts_of(text):
    """'div. A, title V, subtitle B, §514(a)' -> (['div. A', 'title V', 'subtitle B'], '514(a)'). Parts stop at the first §."""
    sm = SEC_RE.search(text)
    head = text[:sm.start()] if sm else text
    head = re.split(r'\bformerly\b', head)[0]
    parts = []
    for p in PART_RE.findall(head):
        p = re.sub(r'\s+', ' ', p.replace('chapter ', 'ch. ').replace('ch.', 'ch. ')).replace('ch.  ', 'ch. ').strip()
        parts.append(p)
    sec = sm.group(1).replace('–', '-').replace('‑', '-') if sm else ''
    return parts, sec


def part_slug(parts):
    """['div. A', 'title V'] -> 'div-a/title-v' (for page addresses)."""
    return '/'.join(re.sub(r'[^a-z0-9]+', '-', p.lower()).strip('-') for p in parts)


def _masked(text):
    """Positions inside [...] or (...) (editorial insertions and parentheticals)."""
    inside, depth = [False] * len(text), 0
    for i, ch in enumerate(text):
        if ch in '[(':
            depth += 1
        inside[i] = depth > 0
        if ch in '])' and depth:
            depth -= 1
    return inside


def segments(entry, outside_only=False):
    """One credit entry -> [(law match, prefix text before it, text after it up to the next law)].
    outside_only: ignore laws cited inside brackets or parentheses (notes: "[title IX of Pub. L. 92-318, enacting ...]")."""
    ms = list(LAW_RE.finditer(entry))
    if outside_only:
        mk = _masked(entry)
        ms = [m for m in ms if not mk[m.start()]]
    out = []
    for i, m in enumerate(ms):
        start = ms[i - 1].end() if i else 0
        end = ms[i + 1].start() if i + 1 < len(ms) else len(entry)
        out.append((m, entry[start:m.start()], entry[m.end():end]))
    return out


def _date_after(text):
    m = DATE_RE.search(text)
    return iso(*m.groups()) if m else ''


def _stat(text):
    m = STAT_RE.search(text)
    return ('%s Stat. %s' % (m.group(1), m.group(2)), m.group(1), m.group(2)) if m else ('', '', '')


def parse_credit(src):
    """Source credit HTML -> {'base': {...}|None, 'added': {...}|None, 'am': [{...}], 'raw': text}.

    base:  {law, label, parts, sec, date, stat}  the act the section is part of, and its section number there
    added: {law, label, parts, sec, date, stat}  the law that added the section to the base act ("as added")
    am:    [{law, label, parts, sec, date, stat, verb}]  every later law named, in order (verb: amended, renumbered, ...)
    """
    text = plain(src).strip()
    text = re.sub(r'^\(|\)\.?$|\.\)$', '', text).strip()
    entries = [e.strip() for e in re.split(r';\s*', text) if e.strip()]
    out = {'base': None, 'added': None, 'am': [], 'raw': text}
    for ei, e in enumerate(entries):
        segs = segments(e)
        if not segs:
            continue
        # the date and Statutes at Large page shared by the entry's laws (each law's own if it has one)
        for si, (m, pre, post) in enumerate(segs):
            law, label, dt = law_of(m)
            rec = {'law': law, 'label': label}
            if m.group('rs'):
                rec['parts'], rec['sec'] = [], RS_RE.match(m.group('rs')).group(1).replace('–', '-')
            else:
                # a law's provisions run until its date, Statutes at Large page or "as added"
                stop = re.search(DATE + r'|\d+[A-Z]?\s+Stat\.|\bas (?:added|amended|renumbered)', post)
                rec['parts'], rec['sec'] = parts_of(post[:stop.start()] if stop else post)
            rec['date'] = dt or _date_after(post) or (_date_after(e) if len(segs) == 1 else '')
            st = _stat(post)
            if not st[0] and len(segs) == 1:
                st = _stat(e)
            rec['stat'] = st[0]
            p = pre.lower()
            if ei == 0 and si == 0:
                out['base'] = rec
                if re.match(r'\s*added\b', p):
                    out['added'] = dict(rec)
            elif ei == 0 and re.search(r'\bas added\b', p) and out['added'] is None:
                out['added'] = rec
            else:
                verb = 'amended'
                for w in ('renumbered', 'redesignated', 'transferred', 'repealed', 'enacted', 'reenacted'):
                    if re.search(r'\b' + w + r'\b', p):
                        verb = w
                        break
                rec['verb'] = verb
                out['am'].append(rec)
    return out


# ---------------------------------------------------------------- short titles

_Q = r'(?:[“"]([^”"]{4,180}?)[”"]|[‘\']((?:[^’\']|[’\'](?!\s*(?:[.,;:)”"\]]|or\b|and\b|$)))+?)[’\'](?=\s*(?:[.,;:)”"\]]|or\b|and\b|$)))'
NAME_RE = re.compile(r'(?:may be cited as|be known as|be referred to as|may be referred to as|shall be cited as|'
                     r'cited as|popularly known as|entitled)\s+(?:the\s+|either\s+the\s+|an?\s+)?' + _Q +
                     r'(?:\s*(?:,?\s*or|and)\s+(?:as\s+)?(?:the\s+)?' + _Q + r')?')
SCOPE_RE = re.compile(r'\b(?:this|that this|the)\s+(Act|title|subtitle|part|subpart|division|chapter|subchapter|'
                      r'section|joint resolution|resolution|amendment|Code)\b', re.I)


def short_titles(note_html, heading=''):
    """A Short Title note -> [{law, label, parts, sec, scope, names: [...], date, stat}], one per law it quotes.

    The note's paragraphs quote a law's own short-title section: "Pub. L. 104–104, title V, §501, Feb. 8, 1996, 110 Stat.
    133, provided that: “This title may be cited as the ‘Communications Decency Act of 1996’.”" The scope ("This title")
    and the law's own parts (title V) say which part of the law the name belongs to."""
    out = []
    for para in re.findall(r'<p>(.*?)</p>', note_html or '', re.S) or [note_html or '']:
        t = plain(para)
        segs = segments(t, outside_only=True)
        om = re.match(r'(?:Section|Sections|Secs?\.)\s+([\w().–-]{1,20})(?:,\s*formerly\s+[^,]{1,20},)?\s+of\s+act\s+', t)
        od = om and not LAW_RE.match(t, om.end()) and DATE_RE.match(t, om.end())
        own_dm, own_sec = (iso(*od.groups()), om.group(1)) if od else ('', '')
        # "Pub. L. 90-321, title VI, §601, as added by Pub. L. 91-508 ..., provided that: 'This title may be cited as ...'":
        # a law cited after "as added/amended by" is not the one the name belongs to
        merged = []
        for m, pre, post in segs:
            if merged and re.search(r'\bas (?:added|amended|renumbered|redesignated)(?: and (?:amended|renumbered))?(?: by)?,?\s*$', pre):
                pm, ppre, ppost = merged[-1]
                merged[-1] = (pm, ppre, ppost + m.group(0) + post)
            else:
                merged.append((m, pre, post))
        for i, (m, pre, post) in enumerate(merged):
            body = post
            names = []
            for nm in NAME_RE.finditer(body):
                for g in nm.groups():
                    if g:
                        g = re.sub(r'\s+', ' ', g).strip().rstrip(',.;')
                        g = re.sub(r'^the\s+', '', g, flags=re.I)
                        if 3 < len(g) < 180 and not re.match(r'^(this|section|sec\.)\b', g, re.I) and g not in names:
                            names.append(g)
            if not names:
                continue
            law, label, dt = law_of(m)
            stop = re.search(DATE + r'|\d+[A-Z]?\s+Stat\.|provided|\bas (?:added|amended)', body)
            parts, sec = parts_of(body[:stop.start()] if stop else body)
            # "Section 77 ... of act Aug. 27, 1894, as added by Pub. L. 94-435 ...; amended Pub. L. 107-273, provided that:
            # 'Sections 73 ... of this Act may be cited as the Wilson Tariff Act'": the name is the dated act's, not the
            # amending law's (the caller resolves the date to the law the note's section comes from)
            if own_dm:
                law, label, dt = 'date:' + own_dm, '', own_dm
                parts, sec = [], own_sec
            first_name = NAME_RE.search(body)
            quoted = re.sub(r'\[[^\]]*\]|\([^)]*\)', ' ', body[:first_name.start()] if first_name else body)
            # a note that names another law ("That title IX of the Education Amendments of 1972 (...; Public Law 92-318)
            # ... may be cited as"; "added ... following the enacting clause of act July 2, 1890 ... 'That this Act'")
            ren = re.search(r'\b(title\s+[IVXLC]+|subtitle\s+[A-Z]+)\s+of\s+[^\[]{3,140}?Public Law\s+(\d+)[–-](\d+)', body[:first_name.start()] if first_name else body)
            if ren:
                law, label, dt = 'pl-%s-%s' % (ren.group(2), ren.group(3)), 'Pub. L. %s–%s' % (ren.group(2), ren.group(3)), ''
                parts, sec = [re.sub(r'\s+', ' ', ren.group(1))], ''
                scope = ren.group(1).split()[0].lower()
            else:
                ec = re.search(r'enacting clause of (?:the\s+)?act\s+', body, re.I)
                lm = ec and LAW_RE.match(body, ec.end())
                dm = ec and not lm and DATE_RE.match(body, ec.end())
                if lm:
                    law, label, dt = law_of(lm)
                    parts, sec = [], ''
                elif dm:
                    law, label, dt = 'date:' + iso(*dm.groups()), '', iso(*dm.groups())   # resolved by the caller
                    parts, sec = [], ''
                sm = re.search(r'[“"‘]\s*(?:That\s+)?(?:this|the)\s+(Act|title|subtitle|part|subpart|division|chapter|subchapter|section|joint resolution|resolution|amendments?)\b', quoted, re.I) \
                    or SCOPE_RE.search(quoted)
                scope = (sm.group(1).lower() if sm else 'act')
                if scope in ('joint resolution', 'resolution', 'code', 'amendments'):
                    scope = 'act'
            # section 1 of a law, cited with no title or division, is the whole act's short-title section, whatever the
            # quotation says ("This title [probably means Pub. L. 107-110 ...]")
            if not parts and re.fullmatch(r'1(?:\(a\))?', sec or '') and scope not in ('act', 'section') and not ren:
                scope = 'act'
            # the name covers the part the scope names: "This title" -> the parts up to the title
            keep = []
            if scope != 'act' and not ren:
                want = {'division': 'div', 'title': 'title', 'subtitle': 'subtitle', 'part': 'part', 'subpart': 'subpart',
                        'chapter': 'ch', 'subchapter': 'ch'}.get(scope)
                if want and any(p.split()[0].rstrip('.') == want for p in parts):
                    for p in parts:
                        keep.append(p)
                        if p.split()[0].rstrip('.') == want:
                            break
            elif ren:
                keep = parts
            # "Pub. L. 98-473, title I, §101(c) ..., provided that: 'This Act may be cited as ...'": the quoted act is one that
            # the title carries, not the whole law
            inner = scope == 'act' and not ren and bool(parts)
            out.append({'law': law, 'label': label, 'parts': keep, 'sec': sec, 'scope': scope, 'names': names, 'inner': inner,
                        'date': dt or _date_after(body), 'stat': _stat(body)[0], 'heading': heading})
    return out


def note_laws(note_html):
    """Laws whose own text a note sets out ("Pub. L. 111–148, title I, §1501(b), ..., provided that: ...") ->
    [(law, label, parts, sec, date, stat)]. Only paragraphs that begin with the law's citation count."""
    out = []
    for para in re.findall(r'<p>(.*?)</p>', note_html or '', re.S):
        t = plain(para).strip()
        m = LAW_RE.match(t) or re.match(r'(?:Section|Sections|Secs?\.)\s+[\w().,\s–-]{1,40}?\s+of\s+', t) and LAW_RE.search(t, 0, 80)
        if not m or 'provided' not in t[:400]:
            continue
        law, label, dt = law_of(m)
        rest = t[m.end():t.find('provided')]
        parts, sec = parts_of(rest)
        out.append((law, label, parts, sec, dt or _date_after(rest), _stat(rest)[0]))
    return out


# "The Civil Rights Act of 1964, referred to in subsec. (a), is Pub. L. 88–352, July 2, 1964, 78 Stat. 241." The Law
# Revision Counsel's References in Text notes name the law the section's text names, in the words the text uses: a
# second, authoritative source of popular names (the Popular Name Table is not reachable from the cloud).
REF_RE = re.compile(r'^(?P<name>.{3,160}?),\s+(?:as\s+)?referred\s+to\s+in\s+(?P<loc>.{1,200}?),\s+(?:is|are|was|were)\s+(?P<rest>.*)$', re.S)
NOT_A_NAME = re.compile(r'^(?:the\s+)?(?:section|sections|secs?\.|subsection|subsec|subsecs|paragraph|par|pars|subparagraph|subpar|'
                        r'clause|cl|chapter|ch\.|subchapter|part|subpart|subtitle|title\s+[0-9]|division|this|such|that|said|'
                        r'the\s+date|date|act\s+(?:of|approved|entitled)\b|act\s+[A-Z][a-z]+\.?\s+\d|an?\s+act\b|the\s+act\b|'
                        r'the\s+amendments?\b|amendments?\s+made|provisions?\b|any\s|each\s|which\b|public\s+law|pub\.)', re.I)
PART_OF_RE = re.compile(r'^(?P<part>(?:title|subtitle|part|division|div\.)\s+[IVXLC0-9A-Z]{1,6})\s+of\s+(?:the\s+)?(?P<act>.+)$', re.I)


def ref_names(note_html):
    """References in Text note -> [(name, law, label, date, stat, parts)], one for each paragraph whose subject is a
    named law ("The Civil Rights Act of 1964", "title VII of the Civil Rights Act of 1964"). A name for a part comes back
    as the act's name with the part in parts; a paragraph about a section or an act known only by date is skipped."""
    out = []
    for para in re.findall(r'<p>(.*?)</p>', note_html or '', re.S):
        t = ' '.join(plain(para).split())
        m = REF_RE.match(t)
        if not m:
            continue
        name = re.sub(r'\s*[\[(][^\])]*[\])]', '', m.group('name'))          # "(15 U.S.C. 1 et seq.)", "[42 U.S.C. ...]"
        name = re.sub(r'^the\s+', '', ' '.join(name.split()), flags=re.I).strip(' ,;“”"')
        name = re.sub(r',?\s+as\s+amended\b.*$|\s+and\s+(?:that|said|such|this)\s+Act\b.*$|,?\s+approved\s+[A-Z][a-z]+\.?\s+\d.*$', '', name).strip(' ,;')
        if NOT_A_NAME.match(name) or not re.search(r'\b(?:Act|Code|Amendments|Resolution|Law|Statute)\b', name) or len(name) > 120:
            continue
        rest = m.group('rest')
        lm = LAW_RE.search(rest, 0, 220)
        if not lm:
            continue
        before = rest[:lm.start()]
        # "section 5 of Pub. L. ...", "subchapter I of chapter 81 of title 5, enacted by Pub. L. 89-554": a section or a
        # piece of another law, not the law itself; only "title VII of" (a part the name can carry) may come first
        left = re.sub(r'\b(?:of|the|and|act|as)\b|[\s,;]', '', PART_RE.sub('', before), flags=re.I)
        if left:
            continue
        law, label, dt = law_of(lm)
        parts = []
        pm = PART_OF_RE.match(name)
        if pm:
            kind, num = pm.group('part').split(None, 1)
            kind = {'division': 'div.'}.get(kind.lower(), kind.lower())
            parts = [f'{kind} {num.upper() if kind != "part" else num}']
            name = re.sub(r'^the\s+', '', pm.group('act'), flags=re.I).strip()
        else:
            p2, _ = parts_of(before)
            parts = p2
        # two laws in one subject ("the X Act and the Y Act", 'the X Act, and “such Act”') name neither alone
        AC = r'\b(?:Act|Code)\b'
        if '“' in name or '"' in name or any(re.search(AC, name[:x.start()]) and re.search(AC, name[x.end():])
                                             for x in re.finditer(r',?\s+and\s+(?:the\s+)?', name)):
            continue
        if not re.match(r'[A-Z0-9]', name) or NOT_A_NAME.match(name) or not re.search(r'\b(?:Act|Code|Amendments|Resolution|Law|Statute)\b', name):
            continue
        out.append((name, law, label, dt or _date_after(rest[lm.end():]), _stat(rest[lm.end():])[0], parts))
    return out


# Defined terms: "(b) The term “employer” means ...", "the terms “State” and “United States” include ...",
# "“Commission” means ...". The quoted word is the term; the paragraph is its definition.
DEF_RE = re.compile(r'^(?:\([0-9A-Za-z]{1,6}\)\s*)*(?:[A-Z][\w ,’\'()-]{0,60}?\.?[—–-]?\s+)??(?:(?:In|For(?: the)? purposes? of|As used in)[^“]{0,120}?,?\s*)?'
                    r'(?:the\s+terms?\s+|term\s+)?(“[^”]{1,80}”(?:\s*(?:,|,?\s*and|,?\s*or)\s*“[^”]{1,80}”){0,5})'
                    r'(?:\s*(?:,\s*)?\([^)]{0,80}\))?\s*(?:,\s*)?(?:means|mean|includes|include|has the meaning|have the meaning|shall mean|shall include|refers to|does not include|is defined)\b', re.I)
SCOPE_DEF_RE = re.compile(r'\b(?:for (?:the )?purposes? of|as used in|in)\s+this\s+(section|subsection|part|subpart|subchapter|chapter|title|Act|division|subtitle)\b', re.I)


def definitions(blocks):
    """A section's text blocks [[depth, anchor, html], ...] -> [(term, anchor, scope, text)]. scope is the unit the
    section's own lead-in or the paragraph says the definition is for ('subchapter', 'act', ...), or ''."""
    out, leads = [], {}            # paragraph -> the unit its lead-in names ("(i) Definitions. In this subsection:")
    for depth, anchor, h in blocks or []:
        t = ' '.join(plain(h).split())
        m = DEF_RE.match(t)
        sm = SCOPE_DEF_RE.search(t[:m.start(1)] if m else t[:200])
        if not m:
            if sm:
                leads[anchor] = sm.group(1).lower()
            continue
        if sm:
            scope = sm.group(1).lower()
        else:
            # the nearest lead-in above this paragraph: its own parents first, then the section's opening words
            up = anchor.split('/') if anchor else []
            scope = next((leads[k] for k in ('/'.join(up[:i]) for i in range(len(up) - 1, -1, -1)) if k in leads), '')
        for term in re.findall(r'“([^”]{1,80})”', m.group(1)):
            term = term.strip().rstrip(',.;')
            if 1 < len(term) <= 80 and not re.match(r'^(?:section|subsection|paragraph)\b', term, re.I):
                out.append((term, anchor, scope, t))
    return out
