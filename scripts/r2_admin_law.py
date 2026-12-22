"""Put the administrative-law search and citation files (data/raw/admin/out/) on R2: opinions/adminlaw/<date-time>/x/ (word indexes) and
c/ (citation lists), gzipped. adminlaw/latest.json, which the pages read first, is switched over only when every file is
stored and a few have been read back; then builds older than the two newest are deleted, so an open page keeps working.

    python scripts/r2_admin_law.py [--check]     # --check: size and counts only
Needs boto3 and R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY and R2_ENDPOINT, which the "Administrative law search" workflow has.
"""
import concurrent.futures, gzip, json, os, re, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'raw', 'admin', 'out')
BUCKET, TOP, PUBLIC = 'opinions', 'adminlaw/', 'https://opinions.lexconstitutio.com/'
# records and citing opinions a build must have; fewer means a source was cut short
LEAST = {'dec': 25000, 'nlrb': 60000, 'cfr': 180000, 'regs': 180000, 'rules': 190000, 'docs': 17000}


def main():
    load = lambda *p: json.load(open(os.path.join(OUT, *p), encoding='utf-8'))
    ix, cites = load('x', 'meta.json'), load('cites', 'meta.json')
    short = [f'{k}: {ix.get(k, {}).get("N", 0)}' for k, n in LEAST.items() if ix.get(k, {}).get('N', 0) < n]
    if cites['opinions'] < 100000:
        short.append(f'opinions: {cites["opinions"]}')
    files = {}
    for folder, name in (('x', 'x'), ('cites', 'c')):
        base = os.path.join(OUT, folder)
        for d, _, fs in os.walk(base):
            for f in fs:
                if f not in ('meta.json', 'counts.json'):
                    files[f'{name}/' + os.path.relpath(os.path.join(d, f), base).replace(os.sep, '/')] = os.path.join(d, f)
    print(len(files), 'files,', round(sum(map(os.path.getsize, files.values())) / 1e6), 'MB before compression', 'short: ' + ', '.join(short) if short else '')
    if '--check' in sys.argv:
        return
    if short:
        sys.exit('Not uploaded: the build is missing records.')
    import boto3
    from botocore.config import Config
    s3 = boto3.client('s3', endpoint_url=os.environ['R2_ENDPOINT'], aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'],
                      aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'], region_name='auto',
                      config=Config(max_pool_connections=48, retries={'max_attempts': 6, 'mode': 'standard'}))
    stamp = time.strftime('%Y%m%d-%H%M', time.gmtime())

    def put(key, data, cache):
        s3.put_object(Bucket=BUCKET, Key=key, Body=gzip.compress(data, 9, mtime=0), ContentEncoding='gzip', CacheControl=cache, ContentType='application/json; charset=utf-8')

    def send(item):
        with open(item[1], 'rb') as f:
            put(f'{TOP}{stamp}/{item[0]}', f.read(), 'public, max-age=604800, immutable')
    with concurrent.futures.ThreadPoolExecutor(40) as ex:
        for _ in ex.map(send, files.items()):       # an upload that keeps failing stops the job here, before latest.json changes
            pass
    for f in ('x/dec/p-0.json', 'x/regs/d-0.json', 'c/0.json'):
        with urllib.request.urlopen(urllib.request.Request(f'{PUBLIC}{TOP}{stamp}/{f}', headers={'User-Agent': 'LexConstitutio-build/1.0', 'Accept-Encoding': 'gzip'}), timeout=60) as r:
            json.loads(gzip.decompress(r.read()))
    put(TOP + 'latest.json', json.dumps({'dir': stamp, 'built': cites['built'], 'x': ix, 'c': cites}, separators=(',', ':')).encode(), 'public, max-age=300')
    print('live:', stamp, flush=True)
    dirs = [p['Prefix'] for page in s3.get_paginator('list_objects_v2').paginate(Bucket=BUCKET, Prefix=TOP, Delimiter='/') for p in page.get('CommonPrefixes', [])]
    for d in sorted(x for x in dirs if re.fullmatch(re.escape(TOP) + r'\d{8}-\d{4}/', x))[:-2]:
        for page in s3.get_paginator('list_objects_v2').paginate(Bucket=BUCKET, Prefix=d):
            s3.delete_objects(Bucket=BUCKET, Delete={'Objects': [{'Key': o['Key']} for o in page['Contents']], 'Quiet': True})
        print('deleted', d, flush=True)


if __name__ == '__main__':
    main()
