"""Two rights declarations the saved copies of the state constitutions lack: Kansas's Bill of Rights (Revisor of Statutes) and
Maryland's Declaration of Rights (Maryland State Archives, Maryland Manual).

    python scripts/cons_rights.py --fetch     # official pages -> data/state-const/rights.json
    python scripts/cons_rights.py --check     # the outlines on R2 with the declaration added, and a few texts; writes nothing
    python scripts/cons_rights.py --upload    # add them to the constitutions in the state code reader on R2 (needs the R2 keys;
                                              # GitHub: workflow "State constitutions rights declarations")

Keys: "BR-10" (Kan. Const. Bill of Rts. § 10), "DR-24" (Md. Decl. of Rts. art. 24). Run --upload again after Kansas's or Maryland's
constitution is rebuilt from the statutes data on the PC: that build doesn't have these parts.
"""
import gzip
import html
import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data', 'state-const', 'rights.json')
UA = {'User-Agent': 'LexConstitutio-build/1.0', 'Accept-Encoding': 'gzip'}
KS = 'https://ksrevisor.gov/'
MD = 'https://msa.maryland.gov/msa/mdmanual/43const/html/00dec.html'
R2 = 'https://statutes.lexconstitutio.com/usc/'
SHARD = 'rights'


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        b = r.read()
        b = gzip.decompress(b) if r.headers.get('Content-Encoding') == 'gzip' else b
    try:
        return b.decode('utf-8')
    except UnicodeDecodeError:
        return b.decode('cp1252', 'replace')


def plain(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s))).strip()


def kansas():
    s = get(KS + 'kanconst.html')
    part = s[s.index('BILL OF RIGHTS</p>'):]
    part = part[:part.index('Article 1.')]
    out = []
    for n, url, head in re.findall(r'&sect;&nbsp;(\d+)\.&nbsp;<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', part, re.S):
        p = get(KS + url)
        time.sleep(1)
        p = re.sub(r'<span class="(?:stat_number|history)">.*?</span>', '', p, flags=re.S)      # the number, heading and "History:"
        paras = [(c, plain(t)) for c, t in re.findall(r'<p class="([^"]+)"[^>]*>(.*?)</p>', p, re.S)]
        text = [t for c, t in paras if c.startswith('ksa_stat') and 'hist' not in c and t]
        hist = [t for c, t in paras if 'hist' in c and t]
        if not text:
            sys.exit(f'no text found for Kansas section {n}: {KS + url}')
        out.append([n, plain(head).replace('of pubic to', 'of public to'), text, ' '.join(hist)])
    return out


def maryland():
    s = get(MD)
    s = s[s.index('DECLARATION OF RIGHTS.</h2>'):s.index('<h4>', s.index('DECLARATION OF RIGHTS.</h2>'))]
    out = []
    for m in re.finditer(r'<b>Art(?:icle|\.) ?(\d+)\.</b>(.*?)(?=<b>Art|\Z)', s, re.S):
        paras = [plain(p) for p in re.split(r'<p>|<br>\s*<br>', m.group(2))]
        paras = [p for p in paras if p]
        if paras[0] == '(a)':
            paras[:2] = ['(a) ' + paras[1]]
        w = paras[0].split()
        out.append([m.group(1), ' '.join(w[:10]).rstrip(',;') + (' …' if len(w) > 10 else ''), paras, ''])
    return out


CFG = {'ks': ('BR', 'Bill of Rights', 'Bill of Rts. § {}.', 'https://ksrevisor.gov/kanconst.html'),
       'md': ('DR', 'Declaration of Rights', 'Decl. of Rts. Art. {}.', MD)}


def read_js(s):
    return json.loads(re.search(r'\]\s*=\s*(\{.*\});?\s*$', s, re.S).group(1))


def add(st, outline, secs):
    """The outline with the declaration at its head, and the text file that holds it."""
    pre, title, n, _ = CFG[st]
    kids = [[f'{pre}-{x[0]}', x[1], '', SHARD] for x in secs]
    outline['tree'] = [t for t in outline['tree'] if t[2] != title]
    at = 1 if outline['tree'][0][0] == 'Preamble' else 0
    outline['tree'].insert(at, ['part', '', title, kids])
    text = {}
    for num, head, paras, hist in secs:
        t = {'n': n.format(num), 'h': head, 'b': [[0, '', html.escape(p, quote=False)] for p in paras]}
        if hist:
            t['src'] = html.escape(hist, quote=False)
            t['hist'] = [[hist, '', '', '']]
        text[f'{pre}-{num}'] = t
    return outline, text


def main():
    if '--fetch' in sys.argv:
        d = {'ks': kansas(), 'md': maryland()}
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=0)
            f.write('\n')
        print({k: len(v) for k, v in d.items()})
    if '--check' in sys.argv or '--upload' in sys.argv:
        with open(DATA, encoding='utf-8') as f:
            d = json.load(f)
        s3 = None
        if '--upload' in sys.argv:
            import boto3
            s3 = boto3.client('s3', endpoint_url=os.environ['R2_ENDPOINT'], aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'],
                              aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'], region_name='auto')
        for st, secs in d.items():
            t = st + 'cons'
            O, text = add(st, read_js(get(f'{R2}data/t{t}.js?x={int(time.time())}')), secs)
            files = {f'usc/text/{t}/{SHARD}.js': f'window.USC_S=window.USC_S||{{}};window.USC_S["{t}/{SHARD}"]=' + json.dumps(text, ensure_ascii=False, separators=(',', ':')) + ';',
                     f'usc/data/t{t}.js': f'window.USC_T=window.USC_T||{{}};window.USC_T["{t}"]=' + json.dumps(O, ensure_ascii=False, separators=(',', ':')) + ';'}
            for key, body in files.items():      # the text first, so the outline never points at a missing file
                print(key, len(body), body[:160])
                if s3:
                    s3.put_object(Bucket='statutes', Key=key, Body=gzip.compress(body.encode(), 9, mtime=0), ContentEncoding='gzip',
                                  ContentType='application/javascript; charset=utf-8')


if __name__ == '__main__':
    main()
