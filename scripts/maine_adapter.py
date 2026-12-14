"""Maine Revised Statutes, Office of the Revisor of Statutes title downloads."""
from pathlib import Path
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

from statefetch_common import Fetcher

ROOT = Path(__file__).resolve().parents[1] / 'data/raw/statecodes/me'
HOST = 'https://legislature.maine.gov/legis/statutes/'
HOME = HOST + 'homepage.html'
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def index():
    page = (ROOT/'index.html').read_text(encoding='utf8',errors='replace')
    nums = re.findall(r'href="([\dA-Z-]+)/title\1ch0sec0\.html"',page)
    if len(set(nums)) != 64 or len(nums) != page.count('ch0sec0'):
        raise ValueError('Check Maine title list')
    return nums


def fetch():
    f = Fetcher(delay=1.25)
    f.get(HOME, str(ROOT/'index.html'))
    for t in index():
        path = ROOT/(t+'.docx')
        f.get(f'{HOST}{t}/title{t}.docx',str(path))
        with zipfile.ZipFile(path) as doc:
            if 'word/document.xml' not in doc.namelist():
                raise ValueError(t)
        print(t, path.stat().st_size, flush=True)
    print('done')


def text(node):
    return ''.join(x.text or '' for x in node.iter(W+'t')).strip()


def rows(t):
    path = ROOT/(t+'.docx')
    cache = path.with_suffix('.json')
    if cache.exists() and cache.stat().st_mtime >= path.stat().st_mtime:
        return json.loads(cache.read_text())
    with zipfile.ZipFile(path) as doc:
        body = ET.fromstring(doc.read('word/document.xml')).find(W+'body')
    result = []
    for p in body:
        if p.tag == W+'tbl':
            data = [[[' '.join(text(x).split()) for x in cell.findall(W+'p')] for cell in row.findall(W+'tc')] for row in p.findall(W+'tr')]
            result.append(['table', data])
            continue
        if p.tag != W+'p':
            if text(p):
                raise ValueError(t)
            continue
        jc = p.find(W+'pPr/'+W+'jc')
        ind = p.find(W+'pPr/'+W+'ind')
        kind = 'heading' if ind is not None and ind.get(W+'hanging')=='720' else 'center' if jc is not None and jc.get(W+'val')=='center' else 'p'
        if text(p):
            result.append([kind,text(p)])
    cache.write_text(json.dumps(result))
    return result


def blocks(entries, group_kind):
    group = None
    current = None
    for i, (kind, line) in enumerate(entries):
        if kind == 'center' and re.fullmatch(r'(PART|SUBPART|SUBTITLE|SUBARTICLE|CHAPTER|ARTICLE|SUBCHAPTER) [\w.-]+',line):
            if current:
                yield current
                current = None
            if line.startswith(group_kind+' '):
                group = (line.split()[1], entries[i+1][1])
        elif kind == 'heading' and line.startswith('\xa7'):
            if current:
                yield current
            key, _, heading = line[1:].partition('.')
            if not group or not re.fullmatch(r'[\w-]+',key):
                raise ValueError(line)
            current = (group,key,heading.strip(),[])
        elif current:
            current[-1].append((kind,line))
    if current:
        yield current


def paragraphs(items):
    path = []
    for kind, line in items:
        if kind == 'table':
            parts = ['<table class="usc-table">']
            for row in line:
                parts.append('<tr>')
                for cell in row:
                    parts.append('<td>'+'<br>'.join(map(html.escape,cell))+'</td>')
                parts.append('</tr>')
            yield [0,'',''.join(parts)+'</table>']
            continue
        label = re.match(r'^(\d+(?:-[A-Z]+)?|[A-Z](?:-[A-Z])?)\.  +', line)
        if label:
            sym = label[1]
            path = [sym] if sym[0].isdigit() else path[:1]+[sym]
            yield [len(path)-1,'/'.join(path),f'<span class="usc-num">{sym}.</span> '+html.escape(line[label.end():])]
        else:
            yield [0,'',html.escape(line)]


def section(key, heading, items):
    sec = dict(n=key+'.',h=heading or key,b=[])
    if len(items)>=2 and items[-2][1]=='SECTION HISTORY':
        sec['src'] = html.escape(items[-1][1])
        items = items[:-2]
    items = [(k,x) for k,x in items if not (isinstance(x,str) and x.startswith("Revisor's Note:"))]
    if not items:
        sec['st'] = 'History only'
        return sec
    first = str(items[0][1])
    if first.replace(' ','')=='(REPEALED)':
        sec['st'] = 'repealed'
    elif first.startswith('(REALLOCATED TO ') or first=='(REALLOCATED)':
        sec['st'] = 'renumbered'
    elif first=='(PLACEHOLDER)':
        sec['st'] = 'reserved'
    sec['b'] = list(paragraphs(items))
    return sec


def build_me():
    from build_state_codes import U, write_jur, or_case
    titles = []
    notice = None
    duplicates = 0
    for t in index():
        tk = 'me'+t.lower().replace('-','')
        data = rows(t)
        if not data[-4][1].startswith('The State of Maine claims') or data[0][1]!='TITLE '+t:
            raise ValueError(f'Check Maine edition {t}')
        disclaimer = ' '.join(data[-3][1].split()).replace(' .','.')
        if 'October 1, 2026' not in disclaimer or (notice and notice!=disclaimer):
            raise ValueError('Check edition and disclaimer before publishing')
        notice = disclaimer
        name = or_case(data[1][1])
        group_kind = 'ARTICLE' if t in ('9-A','11','18-A','18-C') else 'CHAPTER'
        entries = {}
        for group,key,h,items in blocks(data[2:-4],group_kind):
            sec = section(key,h,items)
            if key in entries:
                duplicates += 1
                old = entries[key][1]
                # An old transfer or repeal often shares the current section number.
                if sec.get('st'):
                    continue
                if not old.get('st'):
                    if old['b'] == sec['b'] and old.get('src') == sec.get('src'):
                        continue
                    # Preserve effective-date flags alongside each version and its own source.
                    for version in (old,sec):
                        if version.get('src'):
                            version['b'].append([0,'','<em>Section history</em> '+version.pop('src')])
                    old['b'].extend([[0,'','<strong>'+html.escape(h)+'</strong>'],*sec['b']])
                    continue
                del entries[key]
            entries[key] = (group,sec)
        groups = {}
        sections = []
        for key,(group,sec) in entries.items():
            groups.setdefault(group,[]).append([key,sec['h'],sec.get('st',''),0])
            sections.append((key,sec))
        if not sections:
            raise ValueError(t)
        tree = [[group_kind.lower(),number,or_case(label),kids] for (number,label),kids in groups.items()]
        write_jur(tk,tree,sections)
        U.write_js(str(Path(U.OUT)/f't{tk}.js'),'USC_T',dict(t=tk,h=name,pos=True,tree=tree),tk)
        titles.append(dict(t=tk,num=t,h=name,n=len(sections),live=sum('st' not in s for _,s in sections),
                           sec=HOST+t+'/title'+t+'sec{k}.html'))
    print('Maine',len(titles),sum(x['n'] for x in titles),sum(x['live'] for x in titles),duplicates)
    return dict(name='Maine Revised Statutes',short='M.R.S.',cite='1 M.R.S. \u00a7',ex='402',home=HOME,
                textOnly=True,through='2026-10-01',law='132nd Maine Legislature, Second Regular Session',
                src='Maine Legislature, Office of the Revisor of Statutes. '+notice,titles=titles), []


if __name__ == '__main__' and '--fetch' in sys.argv:
    fetch()
