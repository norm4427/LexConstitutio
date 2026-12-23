"""Copy the folders of site-data/ to Cloudflare R2, where the site reads them.

GitHub Pages publishes everything in docs/ and allows about 1 GB, so big folders of public-domain material live in
site-data/ instead: still in git and still what the scripts read and write, but not published by Pages. Every push
to main runs this script (.github/workflows/site-data.yml), which puts each file at
https://opinions.lexconstitutio.com/site/<folder>/... (bucket "opinions"). The app builds those addresses with bulkUrl().

Some folders of docs/data/ are served from here too (site/data/<folder>/): the ones LC_STORED in docs/index.html names. They stay
where the scripts write them, and .github/workflows/publish.yml leaves them out of the published site. To add one, name it in
LC_STORED, let the upload finish, and only then let publish.yml leave it out.

Public-domain material, freely licensed files and the article index (titles, authors, citations, abstracts) belong here;
never the full text of in-copyright articles. The one folder of article texts (article-text) holds only the articles whose
licence allows copying, listed one by one in data/article_licences.tsv (scripts/article_texts.py).

A file is uploaded when its bytes differ from the stored copy (by MD5, which R2 keeps as the ETag). .js and .json files
are gzipped, with Content-Encoding set, so browsers unpack them. Files that are gone from site-data/ are listed, not
deleted, except in article-text: a text taken out of the repo (its licence or source didn't hold up) must come off the site too. Needs boto3 and the environment variables R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY and R2_ENDPOINT:
    python scripts/r2_site_data.py            # upload what changed
    python scripts/r2_site_data.py --check    # only list the differences
"""
import concurrent.futures, gzip, hashlib, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUCKET, PREFIX = 'opinions', 'site/'


def stored():
    """The folders of docs/data/ that the site reads from here: LC_STORED in docs/index.html."""
    s = open(os.path.join(ROOT, 'docs', 'index.html'), encoding='utf-8').read()
    return re.findall(r"'([a-z-]+)'", re.search(r'window\.LC_STORED = \[([^\]]*)\]', s).group(1))


FOLDERS = {d: 'site-data/' + d for d in sorted(os.listdir(os.path.join(ROOT, 'site-data'))) if os.path.isdir(os.path.join(ROOT, 'site-data', d))}
FOLDERS.update(('data/' + d, 'docs/data/' + d) for d in stored())
TYPES = {'.js': 'application/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8', '.txt': 'text/plain; charset=utf-8'}


def body(path):
    data = open(path, 'rb').read()
    return gzip.compress(data, 9, mtime=0) if path.endswith(('.js', '.json')) else data


def words_meta():
    s = open(os.path.join(ROOT, 'docs', 'data', 'fws-meta.js'), encoding='utf-8').read()
    return json.loads(s[s.index('=') + 1:].rstrip().rstrip(';'))


def sync_words(s3):
    """The founding-era word index (#/words): its 57 MB of shards are not in git, so they are built here from the library texts
    whenever docs/data/fws-meta.js names a version other than the stored one. Returns the number of failed uploads."""
    meta = words_meta()
    v = meta['v']
    try:
        stored = s3.get_object(Bucket=BUCKET, Key=f'{PREFIX}words/version.txt')['Body'].read().decode()
    except s3.exceptions.NoSuchKey:
        stored = ''
    if stored == v or '--check' in sys.argv:
        print(f'words: version {v}, stored {stored or "none"}')
        return 0
    subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'build_word_search.py')], check=True)
    if {**words_meta(), 'v': v} != meta:      # the page's index and the shards must number the same passages
        sys.exit('words: the library texts have changed since fws-meta.js was built: run build_word_search.py and commit fws-meta.js')
    out, failed = os.path.join(ROOT, 'data', 'raw', 'fws'), 0

    def put(f):
        s3.put_object(Bucket=BUCKET, Key=f'{PREFIX}words/{f}', Body=body(os.path.join(out, f)), CacheControl='public, max-age=600',
                      ContentType=TYPES['.js'], ContentEncoding='gzip')
    files = [f for f in os.listdir(out) if f.endswith('.js')]
    with concurrent.futures.ThreadPoolExecutor(24) as ex:
        for job in [ex.submit(put, f) for f in files]:
            try:
                job.result()
            except Exception as e:
                failed += 1
                print('  failed:', type(e).__name__, str(e)[:200])
    if not failed:
        s3.put_object(Bucket=BUCKET, Key=f'{PREFIX}words/version.txt', Body=v.encode(), ContentType=TYPES['.txt'])
    print(f'words: {len(files) - failed} shards uploaded, version {v}', flush=True)
    return failed


def main():
    import boto3
    from botocore.config import Config
    s3 = boto3.client('s3', endpoint_url=os.environ['R2_ENDPOINT'], aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'],
                      aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'], region_name='auto',
                      config=Config(max_pool_connections=32, retries={'max_attempts': 5, 'mode': 'standard'}))
    failed = 0
    for name, src in FOLDERS.items():
        base, have = os.path.join(ROOT, src), {}
        for page in s3.get_paginator('list_objects_v2').paginate(Bucket=BUCKET, Prefix=f'{PREFIX}{name}/'):
            have.update((o['Key'], o['ETag'].strip('"')) for o in page.get('Contents', []))
        files = {f'{PREFIX}{name}/' + os.path.relpath(os.path.join(d, f), base).replace(os.sep, '/'): os.path.join(d, f)
                 for d, _, fs in os.walk(base) for f in fs}
        if not files:
            sys.exit(f'{src} is empty or missing')

        def put(item):
            key, path = item
            data = body(path)
            if have.get(key) == hashlib.md5(data).hexdigest():
                return 0
            if '--check' not in sys.argv:
                extra = {'ContentEncoding': 'gzip'} if path.endswith(('.js', '.json')) else {}
                s3.put_object(Bucket=BUCKET, Key=key, Body=data, CacheControl='public, max-age=600',
                              ContentType=TYPES.get(os.path.splitext(path)[1], 'application/octet-stream'), **extra)
            return 1
        sent = 0
        with concurrent.futures.ThreadPoolExecutor(24) as ex:
            for job in [ex.submit(put, it) for it in files.items()]:
                try:
                    sent += job.result()
                except Exception as e:
                    failed += 1
                    print('  failed:', type(e).__name__, str(e)[:200])
        gone = sorted(set(have) - set(files))
        if name == 'article-text' and '--check' not in sys.argv:
            for key in gone:
                s3.delete_object(Bucket=BUCKET, Key=key)
            print(f'{name}: {len(gone)} deleted')
        print(f'{name}: {len(files)} files, {sent} {"differ" if "--check" in sys.argv else "uploaded"}, {len(gone)} stored but no longer in the repo', gone[:5], flush=True)
    failed += sync_words(s3)
    if failed:
        sys.exit(f'{failed} uploads failed')


if __name__ == '__main__':
    main()
