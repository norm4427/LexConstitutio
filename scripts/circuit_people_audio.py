"""Circuit courts, phase 2b: oral-argument audio, judges and author/panel ids from CourtListener bulk files (no API requests).

  python scripts/circuit_people_audio.py            download the small dumps if missing, then build all three outputs
  python scripts/circuit_people_audio.py --spot 15  also print N random name-matched authors for hand checking
Outputs in data/raw/circuits/:
  audio.json       {clusterId: [[audioId, seconds, mp3Url, pageUrl(, courtUrl)], ...]}  (oral-arguments dump joined by docket id)
  judges.json      {personId: {"n": "First Last", "fjc": "", "cl": CourtListener person page}}  court-of-appeals judges + opinion authors
  people_map.json  {clusterId: {"a": authorPersonId|null, "p": [panel person ids]}}
Author = the lead opinion's author_id; otherwise the author name (shard meta / opinion author string) matched by last name to the one
judge who held a seat on that court on the filing date. Panel = names in the cluster panel/judges string (else shard meta, else the audio
judges string) matched the same way, plus every opinion author_id. Ambiguous or unmatched names are left out. FJC links are written only
when FJC_URLS is True (the slug pattern could not be verified, so it is off). Rerun after circuit_bulk.py finishes (op files change).
Run from the repo root. Then: python scripts/build_circuits.py --index
"""
import bz2, collections, csv, io, json, os, re, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import circuit_bulk as cb  # noqa: E402
import build_circuits as bc  # noqa: E402

ROOT, RAW = 'data/raw/circuits', 'data/raw/cl-bulk'
CA = {f'ca{i}' for i in range(1, 12)} | {'cadc', 'cafc'}
MP3 = 'https://storage.courtlistener.com/'          # HEAD-verified: mp3/<path>_cl.mp3 serves audio/mpeg
FJC_URLS = False
csv.field_size_limit(2 ** 31 - 1)
SUFFIX = {'jr': 'Jr.', 'sr': 'Sr.', '2': 'II', '3': 'III', '4': 'IV', 'ii': 'II', 'iii': 'III', 'iv': 'IV'}


def rows(table):
    f = io.TextIOWrapper(bz2.open(os.path.join(RAW, cb.fname(table)), 'rb'), encoding='utf-8', errors='replace', newline='')
    return csv.DictReader(f, escapechar='\\', doublequote=False)


def ascii_lower(s):
    return unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()


# ---------------------------------------------------------------- people

def load_people():
    """(people {id: row}, seats {court: [(pid, start, end)]}); aliases are folded into their canonical person."""
    people, alias = {}, {}
    for r in rows('people-db-people'):
        people[r['id']] = r
        if r.get('is_alias_of_id'):
            alias[r['id']] = r['is_alias_of_id']
    seats = collections.defaultdict(list)
    for r in rows('people-db-positions'):
        c = r.get('court_id')
        if c not in CA or not r.get('date_start'):
            continue
        pid = alias.get(r['person_id'], r['person_id'])
        end = r.get('date_termination') or '9999-12-31'
        g = r.get('date_granularity_termination') or ''
        if r.get('date_termination'):
            if g == '%Y':
                end = end[:4] + '-12-31'
            elif g == '%Y-%m':
                end = end[:7] + '-31'
        seats[c].append((pid, r['date_start'], end))
    add_fjc_seats(people, alias, seats)
    return people, alias, seats


FJC_BASE = 900000000   # person id for a judge CourtListener's people dump does not have: FJC_BASE + FJC judge id


def add_fjc_seats(people, alias, seats):
    """CourtListener's people dump lags new appointments and senior status (about 100 court of appeals judges since 2010 had
    no seat there in Dec 2026, among them Holly A. Thomas, whose panels were matched to Sidney Thomas). Add every court of
    appeals commission in the Federal Judicial Center's directory (public domain): to the CourtListener person with that FJC
    id, else the one person with the same first and last name, else a new id FJC_BASE + FJC judge id."""
    import build_circuit_judges as bj
    try:
        fjc = bj.load_fjc()
    except Exception as e:   # offline and no cache: keep CourtListener's seats only
        print('FJC directory not available:', e)
        return
    by_fjc, by_name = {}, collections.defaultdict(list)
    for pid, p in people.items():
        if pid in alias:
            continue
        if (p.get('fjc_id') or '').strip():
            by_fjc[p['fjc_id'].strip()] = pid
        by_name[(bj.fold(p.get('name_first')), bj.fold(p.get('name_last')))].append(pid)
    have = {(c, pid) for c, v in seats.items() for pid, _, _ in v}
    for jid, v in fjc.items():
        ca = [x for x in v['pos'] if x[0] in CA and x[2]]
        if not ca:
            continue
        pid = by_fjc.get(jid)
        if not pid:
            hit = by_name.get((bj.fold(v['first']), bj.fold(v['last'])), [])
            pid = hit[0] if len(hit) == 1 else None
        if not pid:
            pid = str(FJC_BASE + int(jid))
            people[pid] = {'id': pid, 'name_first': v['first'], 'name_last': v['last'], 'name_middle': v.get('middle', ''),
                           'name_suffix': v.get('suffix', ''), 'slug': '', 'fjc_id': jid}
        for x in ca:
            if (x[0], pid) not in have:
                seats[x[0]].append((pid, x[2], x[3] or '9999-12-31'))


def last_words(p):
    # fold accents first: "Gelpí" must give "gelpi", not "gelp"
    return re.sub(r"[^a-z' -]", ' ', ascii_lower(p.get('name_last') or '')).replace('-', ' ').split()


def display(p):
    n = f"{p.get('name_first', '')} {p.get('name_last', '')}".strip()
    s = SUFFIX.get((p.get('name_suffix') or '').lower())
    return f'{n} {s}' if s else n


NOISE = re.compile(r"\(.*?\)|\bsitting by designation\b|\bof the (united states )?(court|district|circuit)[^,;]*|\bu\.?s\.?\b|\bunited states\b|"
                   r"\b(before|chief|circuit|district|senior|judges?|justice|associate|retired|honorable|hon|pro tem|per curiam|by designation|"
                   r"active|presiding|emeritus|panel|the)\b\.?", re.I)


def tokens(s):
    """Candidate judge names in a panel/author string, lowercased ascii, one per list item."""
    s = ascii_lower(s).replace('\n', ' ')
    s = re.sub(r',?\s+(jr|sr|ii|iii|iv)\b\.?', '', s)
    s = re.sub(r'\b(with whom|joined by|delivered|dissenting|concurring|opinion)\b.*', '', s)
    s = NOISE.sub(' ', s)
    out = []
    for t in re.split(r'[,;/&]|\band\b', s):
        w = re.sub(r"[^a-z' -]", ' ', t).replace('-', ' ').split()
        if 0 < len(w) <= 5 and 'curiam' not in w:
            out.append(w)
    return out


class Matcher:
    def __init__(self, people, seats):
        self.p, self.seats = people, seats
        self.lw = {}
        for pid in {x[0] for v in seats.values() for x in v}:
            if pid in people:
                self.lw[pid] = last_words(people[pid])

    def active(self, court, date):
        return {pid for pid, a, z in self.seats.get(court, []) if a <= date <= z and pid in self.lw}

    def names(self, s, court, date, act=None):
        """Person ids for each uniquely matched name in s (order kept, no repeats)."""
        act = act if act is not None else self.active(court, date)
        out = []
        for w in tokens(s):
            hits = [pid for pid in act if self.lw[pid] and w[-len(self.lw[pid]):] == self.lw[pid]]
            if len(hits) > 1 and len(w) > len(self.lw[hits[0]]):
                ini = w[0][0]
                hits = [h for h in hits if ascii_lower(self.p[h].get('name_first') or ' ')[:1] == ini]
            if len(hits) == 1 and hits[0] not in out:
                out.append(hits[0])
        return out


# ---------------------------------------------------------------- audio

def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', ascii_lower(s)).strip('-')[:75]


def stage_audio(clusters):
    by_dock = collections.defaultdict(list)
    for cid, c in clusters.items():
        by_dock[c['docket']].append(cid)
    audio, n = collections.defaultdict(list), 0
    for r in rows('oral-arguments'):
        n += 1
        if r.get('blocked') == 't' or r.get('docket_id') not in by_dock:
            continue
        for cid in by_dock[r['docket_id']]:
            if r.get('local_path_mp3'):
                slug = clusters[cid].get('slug') or slugify(r.get('case_name') or r.get('case_name_short'))
                e = [int(r['id']), int(float(r['duration'])) if r.get('duration') else 0, MP3 + r['local_path_mp3'],
                     f"https://www.courtlistener.com/audio/{r['id']}/{slug}/"]
                if r.get('download_url'):
                    e.append(r['download_url'])
                audio[cid].append(e)
    for v in audio.values():
        v.sort()
    with open(os.path.join(ROOT, 'audio.json'), 'w', encoding='utf-8') as f:
        json.dump(audio, f, ensure_ascii=False, separators=(',', ':'))
    cb.log('audio rows read', n, 'clusters with audio', len(audio))
    return audio


def audio_judges(clusters):
    """{docket: judges string} from the audio rows (a last-resort panel source)."""
    d = {c['docket'] for c in clusters.values()}
    out = {}
    for r in rows('oral-arguments'):
        if r.get('docket_id') in d and r.get('judges'):
            out[r['docket_id']] = r['judges']
    return out


# ---------------------------------------------------------------- authors and panels

def lead_rank(o):
    t = (o.get('type') or '').lower()
    return 0 if 'lead' in t or 'combined' in t else 1 if t.startswith('0') and 'concur' not in t and 'dissent' not in t else 2


def main():
    spot = int(sys.argv[sys.argv.index('--spot') + 1]) if '--spot' in sys.argv else 0
    for t in ('people-db-people', 'people-db-positions', 'oral-arguments'):
        cb.download(t)
    clusters = {}
    for line in open(os.path.join(ROOT, 'clusters.jsonl'), encoding='utf-8'):
        c = json.loads(line)
        clusters[c['id']] = c
    flags = bc.load_flags(ROOT)
    con = {cid for v in flags['files'].values() for cid, r in v['c'].items() if r[0]}
    audio = stage_audio(clusters)
    percourt = collections.defaultdict(lambda: [0, 0])
    for cid in con:
        if cid in clusters:
            percourt[clusters[cid]['court']][1] += 1
            percourt[clusters[cid]['court']][0] += cid in audio
    for ct in sorted(percourt, key=lambda x: (len(x), x)):
        a, t = percourt[ct]
        cb.log(f'audio {ct}: {a}/{t} constitutional clusters ({100 * a / max(t, 1):.0f}%)')
    ta, tt = sum(v[0] for v in percourt.values()), sum(v[1] for v in percourt.values())
    cb.log(f'audio total: {ta}/{tt} constitutional clusters')

    people, alias, seats = load_people()
    M = Matcher(people, seats)
    ajud = audio_judges(clusters)
    meta_all = {os.path.basename(p)[:-5]: json.load(open(p, encoding='utf-8')) for p in
                __import__('glob').glob(os.path.join(ROOT, 'meta', '*.json'))}
    pmap, used, stats, samples = {}, set(), collections.Counter(), []
    for key, path in sorted(bc.op_files(ROOT).items()):
        meta = meta_all.get(key, {})
        ops = collections.defaultdict(list)
        for o in bc.read_ops(path):
            ops[o['cluster']].append({k: o.get(k) for k in ('type', 'author', 'author_id')})
        for cid, os_ in ops.items():
            c = clusters.get(cid)
            if not c:
                continue
            court, date = c['court'], (c.get('date_filed') or '')[:10]
            act = M.active(court, date)
            m = meta.get(cid, {})
            os_.sort(key=lead_rank)
            ids = [alias.get(o['author_id'], o['author_id']) for o in os_ if o.get('author_id')]
            lead = os_[0]
            a, how = None, ''
            if lead.get('author_id'):
                a, how = alias.get(lead['author_id'], lead['author_id']), 'id'
            else:
                for src in (m.get('a'), bc.short_author(lead.get('author'))):
                    hit = M.names(src or '', court, date, act)
                    tk = [t for t in tokens(src or '')]
                    if len(hit) == 1 and len(tk) == 1:
                        a, how = hit[0], 'name'
                        samples.append((cid, court, date, src, hit[0]))
                        break
            pstr = c.get('panel') or c.get('judges') or m.get('j') or ajud.get(c['docket']) or ''
            p = M.names(pstr, court, date, act)
            for i in ids + ([a] if a else []):
                if i not in p:
                    p.append(i)
            if a is None and not p:
                continue
            pmap[cid] = {'a': a, 'p': p}
            used.update(p)
            used.add(a) if a else None
            stats[how or 'none'] += 1
    # judges.json: every court-of-appeals judge plus anyone who authored or sat in a mapped cluster
    ids = {pid for v in seats.values() for pid, _, _ in v} | {u for u in used if u}
    judges = {}
    for pid in sorted(ids, key=int):
        p = people.get(pid)
        if not p:
            continue
        judges[pid] = {'n': display(p), 'fjc': '', 'cl': f"https://www.courtlistener.com/person/{pid}/{p.get('slug') or ''}/" if int(pid) < FJC_BASE else ''}
        if FJC_URLS and p.get('fjc_id'):
            judges[pid]['fjc'] = f"https://www.fjc.gov/history/judges/{p.get('slug')}"
    with open(os.path.join(ROOT, 'judges.json'), 'w', encoding='utf-8') as f:
        json.dump(judges, f, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(ROOT, 'people_map.json'), 'w', encoding='utf-8') as f:
        json.dump(pmap, f, separators=(',', ':'))
    cb.log('judges', len(judges), 'people_map clusters', len(pmap), dict(stats))
    # constitutional clusters whose index entry lacks an author today
    lacking = gained = 0
    for key, v in flags['files'].items():
        meta = meta_all.get(key, {})
        for cid, r in v['c'].items():
            if r[0] and cid in meta and cid in clusters and not bc.short_author(meta[cid].get('a')):
                lacking += 1
                gained += bool(pmap.get(cid, {}).get('a'))
    cb.log(f'constitutional index entries lacking "a": {lacking}; gain an author: {gained}')
    if spot:
        import random
        random.seed(3)
        for cid, court, date, src, pid in random.sample(samples, min(spot, len(samples))):
            print(cid, court, date, repr(src), '->', display(people[pid]), '| seat', [(a, z) for q, a, z in seats[court] if q == pid][:2],
                  '| case', clusters[cid]['case_name'][:50])


if __name__ == '__main__':
    main()
