"""Upload the statute history and legislative history files to R2 (bucket "statutes", usc/), gzipped.

    data/raw/uscode/hist/<t>/<section>.js              -> usc/hist/   (build_usc_history.py --build)
    data/raw/uscode/leg/<law>.js                       -> usc/leg/    (build_leg_history.py --build)
    docs/data/usc/hist-index.js, docs/data/usc/h<t>.js -> usc/data/   last, so a page never lists a section whose file is not up yet

Only files whose bytes changed are sent (R2 keeps the MD5 as the ETag). Files a new build no longer has are listed, not
deleted. Needs boto3 and R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY and R2_ENDPOINT, which the "Statute history" workflow has:
    python scripts/r2_statute_history.py [--check]     # --check only counts the differences
"""
import concurrent.futures, glob, gzip, hashlib, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'uscode')
BUCKET = 'statutes'
TYPE = 'application/javascript; charset=utf-8'


def groups():
    """[(prefix, {key: path})] in upload order."""
    out = []
    for name in ('hist', 'leg'):
        base = os.path.join(RAW, name)
        out.append((f'usc/{name}/', {f'usc/{name}/' + os.path.relpath(os.path.join(d, f), base).replace(os.sep, '/'): os.path.join(d, f)
                                     for d, _, fs in os.walk(base) for f in fs if f.endswith('.js')}))
    idx = [p for p in glob.glob(os.path.join(ROOT, 'docs', 'data', 'usc', 'h*.js')) if re.match(r'(hist-index|h\d+)\.js$', os.path.basename(p))]
    out.append(('usc/data/h', {'usc/data/' + os.path.basename(p): p for p in idx}))
    return out


def main(todo=None):
    """todo: [(prefix, {key: path})] of another collection in the same bucket (build_failed_bills.py); default groups()."""
    import boto3
    from botocore.config import Config
    s3 = boto3.client('s3', endpoint_url=os.environ['R2_ENDPOINT'], aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'],
                      aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'], region_name='auto',
                      config=Config(max_pool_connections=32, retries={'max_attempts': 5, 'mode': 'standard'}))
    check = '--check' in sys.argv
    for prefix, files in todo or groups():
        if not files:
            sys.exit(f'{prefix}: nothing built')
        have = {}
        for page in s3.get_paginator('list_objects_v2').paginate(Bucket=BUCKET, Prefix=prefix):
            have.update((o['Key'], o['ETag'].strip('"')) for o in page.get('Contents', []))

        def put(item):
            key, path = item
            with open(path, 'rb') as f:
                data = gzip.compress(f.read(), 9, mtime=0)
            if have.get(key) == hashlib.md5(data).hexdigest():
                return 0, 0
            if not check:
                s3.put_object(Bucket=BUCKET, Key=key, Body=data, ContentEncoding='gzip', ContentType=TYPE, CacheControl='public, max-age=86400')
            return 1, len(data)
        sent = size = failed = 0
        with concurrent.futures.ThreadPoolExecutor(24) as ex:
            for job in [ex.submit(put, it) for it in files.items()]:
                try:
                    n, b = job.result()
                    sent, size = sent + n, size + b
                except Exception as e:
                    failed += 1
                    if failed <= 5:
                        print('  failed:', type(e).__name__, str(e)[:200])
        gone = sorted(set(have) - set(files))
        print(f'{prefix}: {len(files)} files, {sent} {"differ" if check else "uploaded"} ({size / 1e6:.1f} MB), {len(gone)} stored but not in this build', gone[:5], flush=True)
        if failed:
            sys.exit(f'{failed} uploads failed; the index was not updated')


if __name__ == '__main__':
    main()
