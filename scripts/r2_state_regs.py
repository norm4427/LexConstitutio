"""Upload the state regulations build_state_regs.py wrote (data/raw/regs/out/<st>/) to R2: opinions/regs/<st>/, gzipped.

Only files whose bytes changed are sent (R2 keeps the MD5 as the ETag). Files a new build no longer has are listed, not
deleted. Needs boto3 and R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY and R2_ENDPOINT, which the "State regulations" workflow has:
    python scripts/r2_state_regs.py nv [mn sd ...] [--check]
"""
import concurrent.futures, gzip, hashlib, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'raw', 'regs', 'out')
BUCKET = 'opinions'


def main():
    import boto3
    from botocore.config import Config
    s3 = boto3.client('s3', endpoint_url=os.environ['R2_ENDPOINT'], aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'],
                      aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'], region_name='auto',
                      config=Config(max_pool_connections=32, retries={'max_attempts': 5, 'mode': 'standard'}))
    failed = 0
    for st in [a for a in sys.argv[1:] if not a.startswith('-')]:
        base, prefix, have = os.path.join(OUT, st), f'regs/{st}/', {}
        files = {prefix + os.path.relpath(os.path.join(d, f), base).replace(os.sep, '/'): os.path.join(d, f)
                 for d, _, fs in os.walk(base) for f in fs}
        if prefix + 'toc.json' not in files:
            sys.exit(f'{st}: no finished build in {base}')
        for page in s3.get_paginator('list_objects_v2').paginate(Bucket=BUCKET, Prefix=prefix):
            have.update((o['Key'], o['ETag'].strip('"')) for o in page.get('Contents', []))

        def put(item):
            key, path = item
            with open(path, 'rb') as f:
                data = gzip.compress(f.read(), 9, mtime=0)
            if have.get(key) == hashlib.md5(data).hexdigest():
                return 0
            if '--check' not in sys.argv:
                s3.put_object(Bucket=BUCKET, Key=key, Body=data, ContentEncoding='gzip', CacheControl='public, max-age=86400',
                              ContentType='application/json; charset=utf-8')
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
        print(f'{st}: {len(files)} files, {sent} {"differ" if "--check" in sys.argv else "uploaded"}, {len(gone)} stored but not in this build', gone[:5], flush=True)
    if failed:
        sys.exit(f'{failed} uploads failed')


if __name__ == '__main__':
    main()
