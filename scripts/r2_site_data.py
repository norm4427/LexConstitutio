"""Copy the folders of site-data/ to Cloudflare R2, where the site reads them.

GitHub Pages publishes everything in docs/ and allows about 1 GB, so big folders of public-domain material live in
site-data/ instead: still in git and still what the scripts read and write, but not published by Pages. A push to main
that changes them runs this script (.github/workflows/site-data.yml), which puts each file at
https://opinions.lexconstitutio.com/site/<folder>/... (bucket "opinions"). The app builds those addresses with bulkUrl().

Public-domain material, freely licensed files and the article index (titles, authors, citations, abstracts) belong here;
never the full text of in-copyright articles.

A file is uploaded when its bytes differ from the stored copy (by MD5, which R2 keeps as the ETag). .js and .json files
are gzipped, with Content-Encoding set, so browsers unpack them. Files that are gone from site-data/ are listed, not
deleted. Needs boto3 and the environment variables R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY and R2_ENDPOINT:
    python scripts/r2_site_data.py            # upload what changed
    python scripts/r2_site_data.py --check    # only list the differences
"""
import concurrent.futures, gzip, hashlib, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUCKET, PREFIX = 'opinions', 'site/'
FOLDERS = {name: 'site-data/' + name for name in ('articles', 'auth', 'lib', 'executive', 'models', 'state-court-index')}
TYPES = {'.js': 'application/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8', '.txt': 'text/plain; charset=utf-8'}


def body(path):
    data = open(path, 'rb').read()
    return gzip.compress(data, 9, mtime=0) if path.endswith(('.js', '.json')) else data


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
        print(f'{name}: {len(files)} files, {sent} {"differ" if "--check" in sys.argv else "uploaded"}, {len(gone)} stored but no longer in the repo', gone[:5], flush=True)
    if failed:
        sys.exit(f'{failed} uploads failed')


if __name__ == '__main__':
    main()
