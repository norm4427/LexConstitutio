from pathlib import Path
import re, html, json
from build_state_codes import RAW, U, write_jur, st_resolve

ROOT = Path(RAW) / 'mo'


def plain(s):
    return ' '.join(html.unescape(re.sub('<[^>]+>', '', s)).split())


def parse(path, num):
    page = path.read_text(encoding='utf8')
    body = page.partition('<div class="norm" title=')[2].split('<div class="foot"')[0].split('</div><hr>')[0]
    m = re.search(r'<span class="bold">([^<]*)<span>[^<]*</span>(.*?)</span>', body, re.S)
    if not m or plain(m[1]).rstrip('.') != num or '<table' in body:
        print('check', num, plain(m[1]) if m else 'no heading', 'table' if '<table' in body else '')
        return
    head = plain(m[2]).removesuffix(' \u2014').rstrip('.')
    lines = []
    for raw in re.findall(r'<p\b[^>]*>(.*?)</p>', '<p>'+body[m.end():], re.S):
        text = html.escape(plain(raw))
        if not text:
            continue
        for k in sorted(set(re.findall(r'OneSection.aspx\?section=([\w.-]+)"', raw)), key=len, reverse=True):
            text = re.sub(r'(?<![\w."-])'+re.escape(k)+r'(?![\w-]|\.\d)', f'<a data-k="{k}">{k}</a>', text)
        sub = re.match(r'^(\d+\.|\(\d+\)|\([a-z]\)) ', text)
        label = sub[1] if sub else ''
        lines.append([int(label.startswith('(')), label, text[len(label):].strip()])
    original = plain(body[m.end():])
    if ' '.join(plain(b[1]+' '+b[2]) for b in lines) != original:
        print('layout', num)
        return
    if not lines:
        print('empty', num, head[:70])
        return
    parent = ''
    for line in lines:
        label = line[1]
        if label:
            key = label.strip('.()')
            if label.endswith('.'):
                parent = key
            elif parent:
                key = parent+'/'+key
            line[1] = key
            line[2] = f'<span class="usc-num">{label}</span> '+line[2]
    return {'n': num+'.', 'h': head, 'b': lines}


def build_mo():
    data = json.loads((ROOT/'lists.json').read_text())
    home = (ROOT/'home.html').read_text(encoding='utf8')
    groups, chapters, mapping = {}, {}, {}
    for block in home.split('<summary>')[1:]:
        labels = re.findall(r'<span[^>]*>(.*?)</span>', block.split('</summary>')[0])
        if len(labels) < 2:
            continue
        roman, name = plain(labels[1]).split(' ', 1)
        tk = 'mo'+roman.lower()
        groups[tk] = (roman, name, {})
        for c, label in re.findall(r'OneChapter.aspx\?chapter=(\w+)"[^>]*>(.*?)</a>', block):
            mapping[c] = tk
            chapters[c] = plain(label).removeprefix(c).strip()
    have = {}
    for c, num in data['sections']:
        sec = parse(ROOT/'sections'/c/(num+'.html'), num)
        if not sec:
            sec = dict(n=num+'.', h='Consult the Missouri Revisor', st='Source only',
                       b=[[0, '', f'<a href="https://revisor.mo.gov/main/OneSection.aspx?section={num}">Read this section and its effective dates at the Missouri Revisor of Statutes</a>']])
        have[num] = mapping[c]
        groups[mapping[c]][2].setdefault(c, []).append((num, sec))
    titles = []
    for tk, (roman, name, chs) in groups.items():
        if not chs:
            continue
        tree, sections = [], []
        for c, items in chs.items():
            tree.append(['chapter', c, chapters[c], [[k, s['h'], s.get('st',''), 0] for k,s in items]])
            for k,s in items:
                for b in s['b']:
                    b[2] = st_resolve(b[2], have, lambda n,t: f'#/code/{t}/{n}')
            sections.extend(items)
        write_jur(tk, tree, sections)
        U.write_js(str(Path(U.OUT)/f't{tk}.js'), 'USC_T', dict(t=tk,h=name,pos=True,tree=tree), tk)
        titles.append(dict(t=tk,num=roman,h=name,n=len(sections),live=sum('st' not in s for _,s in sections)))
    print(len(titles),len(have))
    return dict(textOnly=True,name='Revised Statutes of Missouri',short='Mo. Rev. Stat.',tl='Title',through='',ex='565.020',
                cite='Mo. Rev. Stat. \u00a7',law='Revised Statutes of Missouri, downloaded December 12\u201313, 2026',
                src='Missouri Revisor of Statutes. Uncertified, unofficial text. Consult the Revisor for effective dates, amendments and notes.',
                home='https://revisor.mo.gov/main/Home.aspx',sec='https://revisor.mo.gov/main/OneSection.aspx?section={k}',
                chmap=mapping,titles=titles), []
