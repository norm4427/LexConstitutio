"""How much is stored on Cloudflare R2, by bucket and folder, against the free 10 GB. Read-only: it lists, never writes or deletes.

Run by the workflow "R2 storage report" (.github/workflows/r2-usage.yml). Needs boto3 and the environment variables
R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY and R2_ENDPOINT:
    python scripts/r2_usage.py
"""
import collections, os

FREE = 10e9
KNOWN = ['opinions', 'statutes', 'lex-audio']


def main():
    import boto3
    s3 = boto3.client('s3', endpoint_url=os.environ['R2_ENDPOINT'], aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'],
                      aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'], region_name='auto')
    try:
        names = [b['Name'] for b in s3.list_buckets()['Buckets']]
        print('every bucket in the account:', ', '.join(names))
    except Exception as e:
        names = KNOWN
        print('cannot list the buckets', type(e).__name__, '- reading the known ones; any other bucket is not counted')
    total, missed = 0, []
    for b in names:
        size, count, last, days = collections.Counter(), collections.Counter(), {}, collections.Counter()
        try:
            for page in s3.get_paginator('list_objects_v2').paginate(Bucket=b):
                for o in page.get('Contents', []):
                    parts, day = o['Key'].split('/')[:-1], o['LastModified'].strftime('%Y-%m-%d')
                    days[day] += o['Size']
                    for n in range(min(len(parts), 3) + 1):
                        k = '/'.join(parts[:n])
                        size[k] += o['Size']
                        count[k] += 1
                        last[k] = max(last.get(k, ''), day)
        except Exception as e:
            missed.append(b)
            print(f'\n== {b}: not readable ({type(e).__name__})')
            continue
        total += size['']
        print(f'\n== {b}: {size[""] / 1e6:,.1f} MB, {count[""]:,} files')
        for k in sorted(size):
            if k and (k.count('/') < 1 or size[k] >= 5e6):
                print(f'{size[k] / 1e6:10,.1f} MB {count[k]:9,}  last {last[k]}  {k}/')
        print('by day last written:', ', '.join(f'{d} {v / 1e6:,.0f}' for d, v in sorted(days.items())))
        try:      # uploads that were never finished also count as storage
            open_ = [u for p in s3.get_paginator('list_multipart_uploads').paginate(Bucket=b) for u in p.get('Uploads', [])]
            print('unfinished uploads:', len(open_))
        except Exception as e:
            print('unfinished uploads: not readable', type(e).__name__)
    print(f'\nTOTAL {total / 1e9:.3f} GB of {FREE / 1e9:.0f} GB free ({total / FREE:.0%})', f'NOT COUNTED: {missed}' if missed else '')


if __name__ == '__main__':
    main()
