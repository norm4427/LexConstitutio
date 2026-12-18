"""Package reviewed CFR builds as non-executable gzip JSON on the CFR data branch."""
import argparse
import gzip
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'docs/data/usc/cfr'
PUBLISH = ROOT / 'data/raw/cfr-publish'
INDEX = ROOT / 'docs/data/cfr'


def payload(path):
    return path.read_bytes().split(b']=', 1)[1].rstrip(b';')


def package(title):
    index = json.loads(payload(BUILD / f't{title}.js'))
    dest = PUBLISH / title
    dest.mkdir(exist_ok=True, parents=True)
    INDEX.mkdir(exist_ok=True, parents=True)
    manifest = {}
    for number, label in index['parts']:
        if not re.fullmatch(r'[0-9A-Za-z][0-9A-Za-z._-]*', number) or number in manifest:
            raise ValueError(number)
        data = payload(BUILD / title / f'p{number}.js')
        blob = gzip.compress(data, compresslevel=6, mtime=0)
        manifest[number] = hashlib.sha256(blob).hexdigest()
        (dest / f'{number}.json.gz').write_bytes(blob)
    index['sha256'] = manifest
    (INDEX / f't{title}.json').write_text(json.dumps(index, ensure_ascii=False, separators=(',', ':')), encoding='utf8')
    return len(manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('titles', nargs='*', type=int)
    args = parser.parse_args()
    for n in args.titles or [i for i in range(1, 51) if i != 35]:
        print(n, package(str(n)), flush=True)
