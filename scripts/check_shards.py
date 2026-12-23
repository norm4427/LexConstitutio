"""Is every data file the site expects there? Large collections are split into many small files, and a missing one shows only as a
search that finds less. This works out from each collection's own index which files it should have, and fails when one is missing
or cut short.

  python scripts/check_shards.py               the files in docs/data and site-data
  python scripts/check_shards.py --live [N]    instead the published copies on R2: N files of each collection picked at random (default 150;
                                               0 = every file), asked for by HEAD only
  python scripts/check_shards.py --write       also write docs/data/manifest.json: every collection, its files, records and size, for
                                               anyone who wants to check coverage with a program (linked from "What's covered")
stamp.sh runs --write; tests/test_shards.py runs the first; the "Site data to R2" workflow runs --live after each upload.
"""
import concurrent.futures, glob, json, math, os, random, re, sys, time, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
DATA, SITE = os.path.join(ROOT, 'docs', 'data'), os.path.join(ROOT, 'site-data')
R2 = 'https://opinions.lexconstitutio.com/'


def stored():
    """the folders of docs/data the site reads from R2 (scripts/r2_site_data.py)"""
    s = open(os.path.join(ROOT, 'docs', 'index.html'), encoding='utf-8').read()
    return re.findall(r"'([a-z-]+)'", re.search(r'window\.LC_STORED = \[([^\]]*)\]', s).group(1))


def js(path):
    with open(os.path.join(DATA, path), encoding='utf-8') as f:
        s = f.read()
    return json.JSONDecoder().raw_decode(s, re.search(r'=\s*(?=[\[{"])', s).end())[0]


def run(a, n, end='.js'):
    return [f'{a}{i}{end}' for i in range(n)]


HEX = [f'{i:02x}.js' for i in range(256)]


def index_files(m):
    """a word index: its lists by hash, and its documents in blocks"""
    return run('p-', m['shards']) + run('d-', math.ceil(m['N'] / m['block']))


def collections():
    """(name, what it is, folder in docs/data or web address, files it should have, records or None)"""
    c = js('coverage.js')
    op, sx, rs, ox, ux, ax, words = (js(f) for f in ('op-index.js', 'sx/meta.js', 'rs/meta.js', 'optext-meta.js', 'usctext-meta.js',
                                                     'arttext-meta.js', 'optext-words/index.js'))
    n = {'cases': sum(v[0] for v in c['sc'].values()), 'circuit': sum(sum(m.values()) for m in c['ca'].values())}
    years = lambda f: [f'{y}.js' for y in js(f)]
    out = [
        ('case', 'Case pages: header and overview', 'case', HEX, n['cases']),
        ('casex', 'Case pages: citation data', 'casex', HEX, None),
        ('cited', 'Cases each Supreme Court opinion cites', 'cited', HEX, None),
        ('art', 'Article pages', 'art', HEX, None),
        ('op', 'Supreme Court opinions kept with the site', 'op', [i.replace('/', '_') + '.js' for i in op['ids']], len(op['ids'])),
        ('op-r2', 'Other Supreme Court opinions', op['base'], [i.replace('/', '_') + '.js' for i in op['r2']], len(op['r2'])),
        ('citator', 'Later decisions citing each case', 'citator', years('citator-index.js'), None),
        ('headnotes', 'Headnotes', 'headnotes', years('headnotes-index.js'), None),
        ('circuit-index', 'Courts of appeals decisions, by court and year', 'circuit-index', sorted(os.listdir(os.path.join(DATA, 'circuit-index'))), n['circuit']),
        ('ddc', 'Federal district court decisions, District of Columbia', 'ddc', sorted(os.listdir(os.path.join(DATA, 'ddc'))), None),
        ('precedents', 'Precedents', 'precedents', years('precedents-index.js'), None),
        ('summaries', 'Case summaries', 'summaries', years('summaries-index.js'), None),
        ('aibriefs', 'AI-generated briefs', 'aibriefs', years('aibriefs-index.js'), None),
        ('parties', 'Parties', 'parties', years('parties-index.js'), None),
        ('argstats', 'Oral argument statistics', 'argstats', years('argstats-index.js'), None),
        ('snb', 'Similar articles', 'snb', [f'art-{d}.js' for d in js('snb-index.js')['d']], None),
        ('doctrine-paths', 'Doctrine reading orders', 'doctrine-paths', years('doctrine-paths/index.js'), None),
        ('site-search', 'Site search', 'sx', index_files(sx), sx['N']),
        ('article-words', 'Article word search', 'as', run('p-', js('as/index.js')['shards']) + run('m-', js('as/index.js')['shards']), js('as/index.js')['n']),
        ('assistant', 'Research assistant passages', 'rs', run('x-', rs['shards']) + run('t-', math.ceil(rs['n'] / rs['per'])), rs['n']),
        ('opinion-words', 'Words of opinion search', 'optext-words', [f + '.js' for f in words['files']], words['n']),
        ('opinion-search', 'Opinion text search', ox['base'], index_files(ox), ox['N']),
        ('code-search', 'U.S. Code text search', ux['base'], index_files(ux), ux['N']),
        ('article-search', 'Article text search', ax.get('base') or R2 + 'site/article-text/ix/', index_files(ax), ax['N']),
    ]
    for d in sorted(os.listdir(SITE)):                   # mirrored from the repository to R2 (r2_site_data.py)
        base = os.path.join(SITE, d)
        fs = sorted(os.path.relpath(os.path.join(p, f), base).replace(os.sep, '/') for p, _, names in os.walk(base) for f in names)
        out.append(('site/' + d, 'Files served from storage: ' + d, R2 + f'site/{d}/', fs, None))
    return out


def whole(path):
    """a data file that was cut short doesn't end where a script ends"""
    n = os.path.getsize(path)
    with open(path, 'rb') as f:
        f.seek(max(0, n - 8))
        return n > 8 and f.read().rstrip()[-1:] in b';})]'


def head(url):
    for wait in (1, 3, 0):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'site-data-check'}), timeout=30) as r:
                return r.status == 200
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return False
        except OSError:
            pass
        time.sleep(wait)
    return False


def main(live=None, write=False):
    bad, rows, kept = [], [], stored()
    for name, what, where, files, records in collections():
        row = {'name': name, 'what': what, 'files': len(files)}
        if records:
            row['records'] = records
        if not files:
            bad.append(f'{name}: its index lists no files')
        if live is not None and where in kept:
            where = R2 + f'site/data/{where}/'
        if where.startswith('http'):
            row['address'] = where
            if live is not None:
                pick = files if not live or live >= len(files) else random.sample(files, live)
                with concurrent.futures.ThreadPoolExecutor(24) as ex:
                    lost = [f for f, ok in zip(pick, ex.map(lambda f: head(where + f), pick)) if not ok]
                print(f'{name}: {len(pick) - len(lost)} of {len(pick)} published files answer')
                if lost:
                    bad.append(f'{name}: {len(lost)} of {len(pick)} published files missing, such as {", ".join(lost[:3])}')
        elif live is None:
            paths = [os.path.join(DATA, where, f) for f in files]
            lost = [f for f, p in zip(files, paths) if not os.path.exists(p)]
            cut = [f for f, p in zip(files, paths) if os.path.exists(p) and not whole(p)]
            if lost:
                bad.append(f'{name}: {len(lost)} of {len(files)} files missing, such as {", ".join(lost[:3])}')
            if cut:
                bad.append(f'{name}: {len(cut)} files cut short, such as {", ".join(cut[:3])}')
            row['address'] = R2 + f'site/data/{where}/' if where in kept else f'data/{where}/'
            row['bytes'] = sum(os.path.getsize(p) for p in paths if os.path.exists(p))
        rows.append(row)
    if write:
        with open(os.path.join(DATA, 'manifest.json'), 'w', encoding='utf-8', newline='\n') as f:
            json.dump({'note': 'Every collection the site reads, with the number of files and records it should hold. Counts by court and decade: data/coverage.js.',
                       'collections': rows}, f, ensure_ascii=False, indent=1)
            f.write('\n')
    for b in bad:
        print('MISSING', b)
    print(f'{len(rows)} collections, {sum(r["files"] for r in rows):,} files' + ('' if bad else ': none missing'))
    return bad


if __name__ == '__main__':
    a = sys.argv[1:]
    n = a.index('--live') + 1 if '--live' in a else 0
    sys.exit(1 if main((int(a[n]) if n < len(a) and a[n].isdigit() else 150) if n else None, '--write' in a) else 0)
