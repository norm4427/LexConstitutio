"""Version numbers that change only when a file changes, so returning readers don't download the rest again.

Every address the site loads ends in ?v=<version>. With one version for the whole site, each deploy (many a day) made
browsers download every file again. This gives each script, stylesheet, large data file and data folder its own version, the
start of a hash of its contents, and writes them into docs/index.html: on the <script> and <link> addresses, and as
window.LC_FILES for the files loaded later (window.lcUrl in index.html). Whatever is not listed keeps the site-wide
window.LC_VER, which scripts/stamp.sh sets before it runs this:
    python scripts/file_versions.py
Hashes come from git (the staged copy, or the working file where it differs), so nothing is read twice.
"""
import collections, hashlib, json, os, re, subprocess

INDEX, SMALL = 'docs/index.html', 15000      # a data file under SMALL bytes isn't worth a place in the list


def git(*args, feed=None):
    return subprocess.run(['git', '-c', 'core.quotepath=off', *args], input=feed, capture_output=True, check=True, encoding='utf-8').stdout


def blobs():
    """path -> hash of its contents, for docs/ and site-data/ as they are on disk now"""
    where = ['--', 'docs', 'site-data']
    out = {}
    for row in git('ls-files', '-s', '-z', *where).split('\0'):
        if row:
            meta, path = row.split('\t', 1)
            out[path] = meta.split()[1]
    changed = [p for p in git('diff', '--name-only', '-z', *where).split('\0') + git('ls-files', '-o', '--exclude-standard', '-z', *where).split('\0') if p]
    here = [p for p in changed if os.path.isfile(p)]
    for p in set(changed) - set(here):
        out.pop(p, None)
    if here:
        out.update(zip(here, git('hash-object', '--stdin-paths', feed='\n'.join(here) + '\n').split()))
    return out


def main():
    B = blobs()
    files, folders = {}, collections.defaultdict(list)
    for path, sha in sorted(B.items()):
        parts = path.split('/')
        if parts[0] == 'site-data':
            folders['site/' + parts[1]].append(path + sha)
        elif parts[1] == 'data' and len(parts) > 3:
            folders['data/' + parts[2]].append(path + sha)
        elif parts[1] == 'vendor' and len(parts) > 3:
            folders['vendor/' + parts[2]].append(path + sha)
        elif re.fullmatch(r'docs/[^/]+\.(js|css)', path) or (parts[1] == 'data' and os.path.getsize(path) >= SMALL):
            files[path[5:]] = sha[:6]
    files.update({k: hashlib.sha1('\n'.join(v).encode()).hexdigest()[:6] for k, v in folders.items()})
    html = open(INDEX, encoding='utf-8', newline='').read()
    line = f'<script>window.LC_FILES={json.dumps(files, separators=(",", ":"))}</script>'
    new, n = re.subn(r'<script>window\.LC_FILES=[^\n]*?</script>', lambda m: line, html)
    if n != 1:
        raise SystemExit('docs/index.html: expected one window.LC_FILES line, found %d' % n)

    def tag(m):
        p = m.group(2)
        v = files.get(p) or files.get('/'.join(p.split('/')[:2]))
        return f'{m.group(1)}="{p}?v={v}"' if v else m.group(0)
    new = re.sub(r'\b(href|src)="([^"?:]+\.(?:css|js))\?v=[0-9a-z]+"', tag, new)
    if new != html:
        open(INDEX, 'w', encoding='utf-8', newline='').write(new)
    print(f'file versions: {len(files)} files and folders')


if __name__ == '__main__':
    main()
