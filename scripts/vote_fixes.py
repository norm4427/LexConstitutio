"""Corrects docs/data/votes.js where the database's record contradicts the opinions themselves: a justice who filed or joined a dissent
counted in the majority, one who concurred counted as dissenting, or the wrong author of the opinion of the Court.

data/vote_fixes.json: {cases: {id: {case, was, author?, dissent?: {justice: 1 when that justice wrote, else 0}, majority?: {justice: 1 when that justice
wrote separately, else 0}, judgment?: [those of them who agreed with the result only], absent?: [justices who took no part], now: the corrected vote, says: the headings in the opinions that show it}}}. Names are spelled as in votes.js. Safe to run again.
For orders outside the Statistics cohort only, order_author replaces one wrongly listed voter with the omitted author at the same split.
build_votes.py runs this at its end. After it: build_stats.py, build_analytics.py, build_page_picks.py (justice pages), build_justice_profiles.py, flashcard_fixes.py.
    python scripts/vote_fixes.py            apply
    python scripts/vote_fixes.py --scan DIR list contradictions between votes.js and the opinion files in DIR (docs/data/op, data/raw/op_lookup)
    python scripts/vote_fixes.py --nonparticipation [--fetch 100] [--short-lineups] [--roster] > review.jsonl
        Compare cached R2 opinions with votes.js. Repeat to add another batch and regenerate the full report.
        Search for "took no part" and titled judicial notices using "did not take part", "did not participate"
        or "did not sit in this case". Check the printed scope before attributing an absence.
        --short-lineups also flags fewer than nine recorded votes without a body notice. A vacancy, a smaller
        Court or missing text can explain the count. These are leads for checking print, not inferred absences.
        --roster adds the decision date and differences from the justices serving that day to each lead.
        On short lineups without a body notice, separate_opinions flags unlisted justices named in
        separate opinion headings. Check the scope in print. A procedural dissent is not an absence.
        On a title and surname match, notice_ids lists unique matches to serving justices, even without
        a vote record. These names can concern a companion or an earlier decision. Check the printed notice.
        Report cases with no recorded votes separately, even when the opinion has no matching passage.
        Flag listed voters outside their service dates even in a full lineup. A delayed opinion or a bad
        decision date can explain a mismatch. Never infer a vote from a tenure date.
        Check each lead against the U.S. Reports before editing. Without --fetch this makes no requests.
        Standard error gives the first missing ID and a checksum of the index up to that point.
        With --start, verify the earlier prefix separately. A cache hit after a gap does not advance the checkpoint.
"""
import glob, json, os, re, sys, unicodedata
from contextlib import contextmanager
from pathlib import Path

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PATH = 'docs/data/votes.js'
NOTE = '; some lineups corrected from the opinions themselves'


def read(path):
    s = open(path, encoding='utf-8', newline='').read()
    i = s.index('=') + 1
    return s[:i], json.loads(s[i:].rstrip().rstrip(';')), s[len(s.rstrip().rstrip(';')):]


def corrected(r, fix, idx):
    """the record with each named justice on the right side and the right author marked."""
    maj, mino = [list(x) for x in r[2]], [list(x) for x in r[3]]
    n = [r[0], r[1]]
    if 'order_author' in fix:
        # Currie: the author has no SCDB row at all. Only replace an ordinary vote
        # in an otherwise unsigned unanimous order, or accept the corrected lineup.
        change = fix['order_author']
        old, new = idx[change['absent']], idx[change['author']]
        voters = {j for j, _ in maj}
        if (n != [len(maj), 0] or mino or (len(r) > 5 and r[5]) or len(voters) != len(maj)
                or fix['was'] != fix['now'] or fix['now'] != f'{len(maj)}-0'
                or any(k in fix for k in ('absent', 'majority', 'dissent', 'author'))):
            raise ValueError('Unexpected order lineup')
        if old in voters and new not in voters and not any(flag for _, flag in maj):
            maj[maj.index([old, 0])] = [new, 1]
        elif old in voters or [j for j, flag in maj if flag] != [new] or [new, 1] not in maj:
            raise ValueError('Unexpected order author')
        return n + [maj, mino, 1] + r[5:]
    for side, to, other, k in (('dissent', mino, maj, 3), ('majority', maj, mino, 2)):
        for name, wrote in fix.get(side, {}).items():
            j = idx[name]
            here = [x for x in other if x[0] == j]
            if here:
                other.remove(here[0])
                to.append([j, k if wrote else 0])
                n[0 if side == 'majority' else 1] += 1
                n[1 if side == 'majority' else 0] -= 1
            elif side == 'majority' and name == fix.get('author') and not any(x[0] == j for x in maj):
                # Grossman: the database names the writer but leaves his vote blank.
                # Require an explicit majority entry too, and never infer a side in a tie.
                if n[0] <= n[1] or (len(r) > 5 and r[5]) or f'{n[0] + 1}-{n[1]}' != fix['now']:
                    raise ValueError(f'Cannot add {name} to this lineup')
                maj.append([j, 1])
                n[0] += 1
    for name in fix.get('absent', []):
        if any(x[0] == idx[name] for x in maj):
            maj = [x for x in maj if x[0] != idx[name]]
            n[0] -= 1
    if fix.get('author'):
        for x in maj:
            x[1] = 1 if x[0] == idx[fix['author']] else 0 if x[1] == 1 else x[1]
    return n + [maj, mino, 1] + r[5:]   # 1: the case page credits the Court's opinion, not the database


def search_votes(text, fixes):
    """Refresh build_search_v2's display labels without changing postings or document IDs."""
    def replace(match):
        fix = fixes.get(match[2])
        if fix and match[1] == fix['was'].replace('-', '–'):
            return fix['now'].replace('-', '–')
        return match[0]

    return re.sub(r'(?<=vote )(\d+–\d+)(?=","([^"]+)")', replace, text)


def main():
    os.chdir(ROOT)
    F = json.load(open('data/vote_fixes.json', encoding='utf-8'))['cases']
    head, V, tail = read(PATH)
    idx = {j[0]: k for k, j in enumerate(V['j'])}
    done = 0
    for cid, fix in F.items():
        if cid in V['c']:
            new = corrected(V['c'][cid], fix, idx)
            done += new != V['c'][cid]
            V['c'][cid] = new
    if NOTE not in V['src']:
        V['src'] += NOTE
    open(PATH, 'w', encoding='utf-8', newline='').write(head + json.dumps(V, ensure_ascii=False, separators=(',', ':')) + tail)
    for path in glob.glob('docs/data/advocates/*.js') + glob.glob('docs/data/amici/*.js') + ['docs/data/caseindex.js']:   # "Reversed · 7–2" in a list of cases
        s = new = open(path, encoding='utf-8', newline='').read()
        for cid, fix in F.items():
            new = re.sub(r'(\["%s",(?:(?!\["[\w-]+/).){0,500}?"(?:[^"]* · )?)%s(?=")' % (re.escape(cid), fix['was'].replace('-', '–')),
                         lambda m: m[1] + fix['now'].replace('-', '–'), new)
        if new != s:
            open(path, 'w', encoding='utf-8', newline='').write(new)
    for path in Path('docs/data/sx').glob('d-*.js'):
        old = path.read_bytes()
        new = search_votes(old.decode('utf-8'), F).encode('utf-8')
        if new != old:
            path.write_bytes(new)
    print(f'vote fixes: {done} lineups changed, {len(F)} on file')


CHIEFS = [(1789, 'jay'), (1796, 'ellsworth'), (1801, 'marshall'), (1836, 'taney'), (1864, 'chase'), (1874, 'waite'), (1888, 'fuller'), (1910, 'white'),
          (1921, 'taft'), (1930, 'hughes'), (1941, 'stone'), (1946, 'vinson'), (1953, 'warren'), (1969, 'burger'), (1986, 'rehnquist'), (2005, 'roberts')]
fold = lambda s: ''.join(ch for ch in unicodedata.normalize('NFD', s) if not unicodedata.combining(ch))


def surname(s):
    s = re.sub(r'\b(Jr|Sr|II|III)\b\.?', '', fold(s)).replace(',', '').split()
    return re.sub(r'[^a-z]', '', s[-1].lower()) if s else ''


def scan(folder):
    """headings such as "Justice Scalia, with whom Justice Thomas joins, dissenting." against the record. Partial dissents are skipped: the database
    counts them by the judgment."""
    os.chdir(ROOT)
    V, cases = read(PATH)[1], {c['id']: c for c in read('docs/data/scotus.js')[1]['cases']}
    J = [surname(j[0]) for j in V['j']]
    out = []
    for path in sorted(glob.glob(folder + '/*.js')):
        s = open(path, encoding='utf-8').read()
        m = re.search(r'window\.OPINIONS\["([^"]+)"\]\s*=\s*', s)
        r = m and V['c'].get(m[1])
        if not r or not r[2]:
            continue
        ops = json.JSONDecoder().raw_decode(s, m.end())[0].get('ops', [])
        maj, mino = {J[x[0]] for x in r[2]}, {J[x[0]] for x in r[3]}
        c = cases.get(m[1], {})
        chief = ['burger'] if '1969-07' < (c.get('dec') or '') < '1986-09-26' else [b for a, b in CHIEFS if a <= int(c.get('y') or 0)][-1:]
        author = {J[x[0]] for x in r[2] if x[1] == 1}
        lead = surname(ops[0].get('a', '')) if ops and ops[0]['k'] == 'majority' else ''
        found = []
        if author and lead in set(J) - author and not (lead == 'wayne' and 'swayne' in author):   # "Mr. Justice S WAYNE"
            found.append(f"author {ops[0]['a']}")
        for op in ops[1:]:
            text = ' '.join(x[0] if isinstance(x, list) else x for x in op['p'][:3])
            h = re.match(r'(.{0,330}?)\b(dissenting|dissents?|dissented|concurring|concurs?)\b([^.]{0,120})\.', text, re.S | re.I)
            if not h or not re.match(r'\W*(the separate opinion of )?(m\w{1,2}\W* )?(chief )?justice', h[1], re.I) or re.search(r'in part|except|not .{0,30}concur|cannot|unable|my brother|concur with the chief|\bnos?\.|with respect|insofar|as to|with whom.{0,12}concur', h[0], re.I) or \
                    'dissent' in h[0].lower() and 'concur' in h[0].lower() or len(h[1]) > 60 and not re.search('join|with whom', h[1], re.I):
                continue
            letters = re.sub(r'[^a-z ]', '', fold(h[1]).lower().replace('-', ''))
            who = {x for x in maj | mino if re.search(rf'\b{x}\b', letters)} | ({surname(op.get('a', ''))} & (maj | mino))
            who |= set(chief) & (maj | mino) if 'the chief justice' in letters or surname(op.get('a', '')) == 'justice' else set()
            wrong = who & (maj - mino) if 'dissent' in h[0].lower() else who & (mino - maj)
            if wrong:
                found.append(f"{'dissent' if 'dissent' in h[0].lower() else 'majority'} {', '.join(sorted(wrong))}: {h[0][:200]}")
        if found:
            out.append((m[1], cases.get(m[1], {}).get('n'), r[:2], found))
    return out


def participation_sections(raw, cid):
    """Validate the case without running JS. Keep each opinion and footnote separate."""
    s = raw.decode('utf-8')
    m = re.search(r'window\.OPINIONS\["([^"]+)"\]\s*=\s*', s)
    if not m or m[1] != cid:
        raise ValueError('unexpected opinion ID or response')
    obj = json.JSONDecoder().raw_decode(s, m.end())[0]

    def joined(paragraphs):
        text = ' '.join(p[0] if isinstance(p, list) else p for p in paragraphs)
        return ' '.join(text.split())

    sections = []
    for part, op in enumerate(obj['ops']):
        sections.append((part, None, joined(op['p'])))
        for label, paragraphs in op.get('fn') or []:
            sections.append((part, label, joined(paragraphs)))
    if not any(text for _, label, text in sections if label is None):
        raise ValueError('empty opinion')
    return sections


NONPARTICIPATION = re.compile(
    r'\btook[\s‐‑-]+no[\s‐‑-]+part\b|'
    r'\b(?P<alternate>did not (?:take part|participate|sit in this case(?=\.))|'
    # Laird, 406 U.S. 803. Exclude withdrawals from unrelated activities.
    r'withdrew from participation in the consideration or decision of this case)\b', re.I)
JUDICIAL_SUBJECT = re.compile(
    r"(?:The Chief Justice|(?:M[reb]\. )?(?:Chief )?Justice [\w’'-]+)"
    r"(?:, having (?:been indisposed|heard the argument),)?", re.I)


def participation_hits(cid, text, votes, notice_names=None):
    """Report every occurrence, including unnamed Chief Justices and cases with no vote.
    The names are review leads only: a passage may refer to an earlier case."""
    from case_lookup import sentences
    r = votes['c'].get(cid)
    sides = [[votes['j'][i][0] for i, k in side] for side in r[2:4]] if r else [[], []]
    # For an equally divided Court, build_votes.py may record participants
    # without revealing who voted on which side. Keep that distinction.
    unsided = [votes['j'][i][0] for i in r[5]] if r and len(r) > 5 else []
    participants = sides[0] + sides[1] + unsided
    matches = list(NONPARTICIPATION.finditer(text))
    # 399 U.S. 373 gives Stewart and Blackmun different scopes in one
    # sentence. Split only between two verbs, never within a joint subject.
    start = 0
    for i, m in enumerate(matches):
        end = m.end() + 110
        next_start = 0
        if i + 1 < len(matches) and matches[i + 1].start() <= end:
            gap = text[m.end():matches[i + 1].start()]
            split = re.search(r',\s+and\s+(?=(?:Mr\.\s+)?(?:Chief\s+)?Justice\s+\w+\s*$)', gap, re.I)
            if split and not re.search(r'[.!?]|\bjustice\b', gap[:split.start()], re.I):
                end = m.end() + split.start()
                next_start = m.end() + split.end()
        # Remmer, 350 U.S. 382: "Mr. Chief Justice Warren and Mr. Justice Harlan".
        # Keep titles and initials together, but exclude names from the preceding sentence.
        context = text[max(start, m.start() - 200):m.start()]
        start = next_start
        # OCR reads "Mr." as "Me." in 352 U.S. 59 and "Mb." in 383 U.S. 1.
        # Normalize only to locate the boundary, preserving the original passage.
        normalized = re.sub(r'\bM[reb]\.(?=\s+(?:Chief\s+)?Justice\b)', 'Mr.', context, flags=re.I)
        boundary = (sentences(normalized) or [''])[-1]
        before = context.rstrip()[-len(boundary):] if boundary else ''
        # Kordel, 397 U.S. 13, and Hurtado, 110 U.S. 558, use "did not take
        # part". Limit the more general verbs to notices with a judicial subject.
        if m['alternate'] and not JUDICIAL_SUBJECT.fullmatch(before):
            continue
        letters = re.sub('[^a-z ]', '', fold(before).lower().replace(',', ' '))
        names = [n for n in participants if re.search(rf'\b{surname(n)}\b', letters)]
        # An adjacent notice may apply to different dockets in the same opinion.
        notice = sentences(text[m.start():end])[0]
        hit = dict(id=cid, vote=r[:2] if r else None, majority=sides[0], dissent=sides[1], participants=participants,
                   listed_names=names, chief_mentioned=bool(re.search(r'\bchief justice\b|\bC\. *J\.', before, re.I)),
                   passage=(before + ' ' + notice).strip())
        if notice_names:
            # Keep a printed name separate from the participants. For example,
            # 391 U.S. 469 names Fortas, but there is no recorded lineup.
            ids = {notice_names[name] for name in re.findall(r'\bjustice\s+([a-z]+)\b', letters)
                   if name in notice_names}
            # Ex parte Vallandigham: "MILLER, J." follows a separate
            # concurrence. Require the entire subject, not a passing mention.
            suffix = re.fullmatch(r'([a-z]+), J\.(?:, was not present at the argument, and)?',
                                  fold(before), re.I)
            if suffix and suffix[1].lower() in notice_names:
                ids.add(notice_names[suffix[1].lower()])
            if ids:
                hit['notice_ids'] = sorted(ids)
        yield hit


@contextmanager
def downloader_lock(cache):
    """Keep one fetcher per shared cache. The OS releases the lock even after interruption."""
    cache.parent.mkdir(parents=True, exist_ok=True)
    with cache.with_suffix('.nonparticipation.lock').open('a+b') as lock:
        try:
            if os.name == 'nt':
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise SystemExit(f'Cannot lock {cache} for fetching. Check for another downloader: {exc}') from exc
        yield


def tenure_ranges(justices):
    """Use all roles, including a return to the Court after a gap. Dates in justices.js are in English."""
    from datetime import date
    months = 'January February March April May June July August September October November December'.split()

    def iso(value):
        month, day, year = value.replace(',', '').split()
        return date(int(year), months.index(month) + 1, int(day)).isoformat()

    return [(j['id'], iso(r['start']), iso(r['end']) if r.get('end') else '9999-12-31')
            for j in justices for r in j['roles']]


def decision_roster(decision, ranges):
    """Justices serving when the Court disposed of the day's cases."""
    if not decision:
        return set()
    serving = {jid for jid, start, end in ranges if start <= decision <= end}
    # 395 U.S. xv: Warren finished the term's dispositions before Burger
    # took the oath. Both service records include the transition date.
    if decision == '1969-06-23':
        serving.discard('warren-e-burger')
    return serving


def roster_context(decision, row, justices, ranges):
    """A list of differences for print review. A missing vote record is not an empty lineup."""
    if not decision or not row or not sum(row[:2]):
        return None
    serving = decision_roster(decision, ranges)
    listed = {justices[i][1] for side in row[2:4] for i, flag in side}
    if len(row) > 5:
        listed.update(justices[i][1] for i in row[5])
    return dict(date=decision, serving=len(serving), unlisted=sorted(serving - listed),
                outside_tenure=sorted(listed - serving))


def notice_surnames(decision, surnames, ranges):
    """Exclude ambiguous surnames and count a change of role only once."""
    matches = {}
    for jid in decision_roster(decision, ranges):
        if surnames[jid]:
            matches.setdefault(surnames[jid], set()).add(jid)
    return {name: next(iter(ids)) for name, ids in matches.items() if len(ids) == 1}


SEPARATE_HEADING = re.compile(
    r"(?P<signers>(?:Mr\. )?(?:Chief )?Justice [\w’'-]+"
    r"(?:,? with whom .+? (?:concur|concurs|join|joins))?),? (?:dissenting|concurring)\b", re.I)


def unlisted_headings(sections, notice_names, unlisted):
    """Surface counterevidence to a possible absence without assigning votes."""
    from case_lookup import sentences
    found = []
    for part, label, text in sections:
        if not part or label is not None or not text:
            continue
        heading = sentences(text[:350])[0]
        match = SEPARATE_HEADING.match(heading)
        if not match:
            continue
        names = re.findall(r"\bjustice\s+([\w’'-]+)", match['signers'], re.I)
        ids = {notice_names.get(surname(name)) for name in names}.intersection(unlisted)
        if ids:
            found.append(dict(part=part, heading=heading, unlisted=sorted(ids)))
    return found


def scan_r2(limit, start=None, short_lineups=False, roster=False):
    import case_lookup
    if limit:
        with downloader_lock(Path(case_lookup.KEEP)):
            return scan_batch(limit, start, short_lineups, roster)
    return scan_batch(0, start, short_lineups, roster)


def scan_batch(limit, start, short_lineups, roster=False):
    """Read the R2 portion of the site index. Only fetch missing texts when explicitly requested."""
    import case_lookup
    import hashlib
    import time
    import urllib.request
    import urllib.error
    from http.client import IncompleteRead

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None

    index = case_lookup.load('op-index.js')
    votes = case_lookup.load('votes.js')
    if roster:
        dates = {c['id']: c.get('dec') for c in case_lookup.load('scotus.js')['cases']}
        justices = case_lookup.load('justices.js')['justices']
        ranges = tenure_ranges(justices)
        surnames = {j['id']: surname(j.get('last', '')) for j in justices}

    def emit(lead, context):
        if roster:
            lead['roster'] = context
        print(json.dumps(lead), flush=True)

    ids = index['r2']
    offset = ids.index(start) if start else 0
    base = index['base']
    if base != 'https://opinions.lexconstitutio.com/scotus/op/':
        raise ValueError('unexpected R2 origin, check op-index.js before fetching')
    opener = urllib.request.build_opener(NoRedirect)
    fetched = scanned = hits = leads = missing = 0
    next_index = offset
    for pos, cid in enumerate(ids[offset:], offset):
        if not re.fullmatch(r'[\w-]+/[\w-]+', cid):
            raise ValueError(f'unexpected case ID: {cid}')
        name = cid.replace('/', '_') + '.js'
        dest = Path(case_lookup.KEEP) / name
        cached = next((p for p in (dest, Path(ROOT, 'data/raw/op_r2', name)) if p.is_file()), None)
        try:
            if cached:
                sections = participation_sections(cached.read_bytes(), cid)
            elif fetched < limit:
                req = urllib.request.Request(base + name, headers={'User-Agent': 'LexConstitutio-build/1.0'})
                for attempt in range(2):
                    time.sleep(1)
                    try:
                        with opener.open(req, timeout=40) as response:
                            raw = response.read()
                        break
                    except urllib.error.HTTPError:
                        raise
                    except (urllib.error.URLError, TimeoutError, ConnectionError, IncompleteRead):
                        if attempt:
                            raise
                sections = participation_sections(raw, cid)
                dest.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest.with_suffix('.js.part')
                tmp.write_bytes(raw)
                tmp.replace(dest)
                fetched += 1
            else:
                continue
        except (OSError, ValueError, LookupError, TypeError, IncompleteRead) as exc:
            sys.exit(f'{cid}: stopped after {scanned} opinions: {exc}')
        scanned += 1
        if pos == next_index:
            next_index += 1
        row = votes['c'].get(cid)
        context = roster_context(dates.get(cid), row, votes['j'], ranges) if roster else None
        # Orders such as Nebraska v. Iowa (379 U.S. 996) may give no division.
        # Keep the gap distinct from a short lineup or an absence, once per case.
        if roster and (not row or not sum(row[:2])):
            emit(dict(id=cid, vote=None, review='no recorded votes', date=dates.get(cid)), None)
            missing += 1
        body_hit = False
        notice_names = notice_surnames(dates.get(cid), surnames, ranges) if roster else None
        for part, label, text in sections:
            for hit in participation_hits(cid, text, votes, notice_names):
                hit['part'] = part
                if label is not None:
                    hit['footnote'] = label
                else:
                    body_hit = True
                emit(hit, context)
                hits += 1
        # Some transcripts stop at the judgment before the printed notice, e.g. 357 U.S. 300.
        if short_lineups and not body_hit and row and 0 < sum(row[:2]) < 9:
            lead = dict(id=cid, vote=row[:2], review='short lineup without body match')
            if context and context['unlisted']:
                headings = unlisted_headings(sections, notice_names, context['unlisted'])
                if headings:
                    lead['separate_opinions'] = headings
            emit(lead, context)
            leads += 1
        elif not body_hit and context and context['outside_tenure']:
            emit(dict(id=cid, vote=row[:2], review='voter outside recorded tenure'), context)
    print(f'R2: {scanned}/{len(ids) - offset} scanned, {fetched} fetched, {hits} passages for review', file=sys.stderr)
    # Hash the ordered index, not the set of cached files. This can be checked on a fresh checkout.
    digest = hashlib.sha256('\n'.join(ids[:next_index]).encode('utf-8')).hexdigest()
    resume = ids[next_index] if next_index < len(ids) else 'end of index'
    print(f'Contiguous from {start or "beginning"}: {next_index - offset} scanned, next: {resume}. '
          f'First {next_index} index IDs SHA-256: {digest}', file=sys.stderr)
    if short_lineups:
        print(f'Short lineups without a body match for print review: {leads}', file=sys.stderr)
    if roster:
        print(f'Opinions without recorded votes: {missing}', file=sys.stderr)


def participation_cli():
    import argparse
    parser = argparse.ArgumentParser(description='Print R2 nonparticipation leads as JSON lines. Never edits votes.')
    parser.add_argument('--nonparticipation', action='store_true')
    parser.add_argument('--fetch', type=int, default=0, help='maximum new opinions, one request per second')
    parser.add_argument('--start', help='start at this case ID, inclusive')
    parser.add_argument('--short-lineups', action='store_true', help='also report 1–8 votes without a body match')
    parser.add_argument('--roster', action='store_true', help='compare lineups with service dates and flag missing votes')
    args = parser.parse_args()
    if args.fetch < 0:
        parser.error('--fetch must be nonnegative')
    scan_r2(args.fetch, args.start, args.short_lineups, args.roster)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--scan']:
        for x in scan(os.path.abspath(sys.argv[2])):
            print(x[0], x[1], f'{x[2][0]}-{x[2][1]}', ' || '.join(x[3]), sep=' | ')
    elif sys.argv[1:2] == ['--nonparticipation']:
        participation_cli()
    elif sys.argv[1:]:
        sys.exit(__doc__)
    else:
        main()
