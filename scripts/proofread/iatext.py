import sys, re, html, urllib.request, os, time
# usage: iatext.py OUTDIR ID [ID...]  -> OUTDIR/ID.txt  (archive.org stream view of the _djvu.txt)
out = sys.argv[1]
for ident in sys.argv[2:]:
    p = os.path.join(out, ident + '.txt')
    if os.path.exists(p) and os.path.getsize(p) > 1000: continue
    url = f'https://archive.org/stream/{ident}/{ident}_djvu.txt'
    for k in range(3):
        try:
            s = urllib.request.urlopen(url, timeout=120).read().decode('utf-8', 'replace'); break
        except Exception as e:
            print('retry', ident, e); time.sleep(5); s = ''
    m = re.search(r'<pre[^>]*>(.*?)</pre>', s, re.S)
    t = html.unescape(m.group(1)) if m else ''
    open(p, 'w', encoding='utf-8').write(t)
    print(ident, len(t))
