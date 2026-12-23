"""Takes the North Carolina administrative decisions off R2 when an upload turns out to hold private people's home addresses
(used twice on Dec 23, 2026). Only files under agency/ncoah/ stored before the script starts go; the site hides the set or shows
"not found" until the next upload. Also lists every other copy the bucket may hold, without changing it. `--delete` removes; without it the script only counts."""
import os, sys, datetime, collections

import boto3

BUCKET, TOP = 'opinions', 'agency/ncoah/'
CUTOFF = datetime.datetime.now(datetime.timezone.utc)
s3 = boto3.client('s3', endpoint_url=os.environ['R2_ENDPOINT'], aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'],
                  aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'], region_name='auto')


def objects(prefix=''):
    for page in s3.get_paginator('list_objects_v2').paginate(Bucket=BUCKET, Prefix=prefix):
        yield from page.get('Contents', [])


mine = list(objects(TOP))
old = [o['Key'] for o in mine if o['LastModified'] < CUTOFF]
print(len(mine), 'files under', TOP, '·', len(old), 'to go')
if mine:
    print('stored from', min(o['LastModified'] for o in mine), 'to', max(o['LastModified'] for o in mine))
if '--delete' in sys.argv:
    assert all(k.startswith(TOP) for k in old)
    for i in range(0, len(old), 1000):
        r = s3.delete_objects(Bucket=BUCKET, Delete={'Objects': [{'Key': k} for k in old[i:i + 1000]], 'Quiet': True})
        if r.get('Errors'):
            raise SystemExit(f"{len(r['Errors'])} files not deleted: {r['Errors'][:3]}")
    print('deleted', len(old), '· left:', sum(1 for _ in objects(TOP)))
tops, other = collections.Counter(), []
for o in objects():
    tops['/'.join(o['Key'].split('/')[:2]) if '/' in o['Key'] else '(top)'] += 1
    if 'ncoah' in o['Key'].lower() and not o['Key'].startswith(TOP):
        other.append(o['Key'])
print('other files named for this set:', len(other), other[:20])
print('folders that may be backups:', {k: n for k, n in tops.items() if any(w in k.lower() for w in ('backup', 'bak', 'repair', 'old', 'copy'))})
