"""Nebraska Revised Statutes. Fetch printable chapters at the Legislature's crawl delay."""
from pathlib import Path
from datetime import date, datetime
import html
import re
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1] / 'data/raw/statecodes/ne'
HOST = 'https://nebraskalegislature.gov/laws/'
HOME = HOST + 'browse-statutes.php'


def index():
    page = (ROOT/'index.html').read_text(encoding='utf8')
    rows = re.findall(r'<span class="col-md-9[^"]*">\s*([^<]+)</span>\s*<span[^>]*><a href="/laws/display-chapters.php\?chapter=(\d+)"', page)
    if len(rows) != page.count('display-chapters.php?chapter=') or len({c for _, c in rows}) != 90:
        raise ValueError('Recheck the chapter index before building Nebraska')
    return {c: html.unescape(name.strip()) for name,c in rows}


def download(url, path):
    if path.exists():
        return
    for attempt in range(6):
        time.sleep(3.1 * 2**attempt)
        try:
            with urllib.request.urlopen(url, timeout=90) as response:
                data = response.read()
            if b'</html>' not in data.lower() or b'access denied' in data.lower()[:1000]:
                raise ValueError(url)
            temp = path.with_suffix('.tmp')
            temp.write_bytes(data)
            temp.replace(path)
            print(path.name, len(data), flush=True)
            return
        except urllib.error.HTTPError as exc:
            if exc.code < 500 or attempt == 5:
                raise
        except OSError:
            if attempt == 5:
                raise


def fetch():
    ROOT.mkdir(exist_ok=True, parents=True)
    download(HOME, ROOT/'index.html')
    for c in index():
        download(HOST+'display-chapters.php?chapter='+c, ROOT/(c+'.html'))
    print('done')


def plain(markup):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', '', markup)).split())


def sections(c):
    # The Legislature mixes Windows-1252 degree signs with UTF-8 in boundary descriptions.
    page = (ROOT/(c+'.html')).read_bytes().decode('utf8','surrogateescape')
    page = re.sub(r'[\udc80-\udcff]',lambda m: bytes([ord(m[0])-0xdc00]).decode('cp1252'),page)
    parts = page.split('<div class="printwidth">')[1:]
    if not parts or len(parts) != page.count('class="printwidth"'):
        raise ValueError(f'Unexpected chapter layout {c}')
    for frag in parts:
        heading, sep, rest = frag.partition('</strong>')
        if not sep:
            raise ValueError(f'Unexpected heading {c}: {frag[:80]}')
        key, sep, h = plain(heading).partition('. ')
        key = key.strip()
        if not sep or not re.fullmatch(c+r'-\d+(?:,\d+)?(?:\.\d+)*', key):
            raise ValueError((c,key,h[:60]))
        # Everything after the first nested div is source, annotations or cross references.
        body = rest.split('<div',1)[0]
        source = re.search(r'<div class="source">(.*?)</div>', rest, re.S)
        credit = ''
        if source:
            credit = plain(re.sub(r'<br\s*/?>', ' ', source[1], flags=re.I)).removeprefix('Source:').strip()
            credit = re.split(r'(?:Revisor.s )?Notes?:',credit,1,flags=re.I)[0].strip()
            credit = re.sub(r'(?<=[\d.])(?=(?:Effective|Operative|Termination) Date:)', ' ', credit)
        if h.startswith('Note:'):
            # These entries contain only editorial history. Link to the original.
            if plain(body):
                raise ValueError('Review note and text at '+key)
            h = 'Legislative note'
        yield key, h, body, credit


def inline(raw, have):
    # Only retain links whose printed citation and target agree. Strip presentation attributes.
    def tag(m):
        name = m[1].lower()
        if name in ('table','tr','td','th','em','sup','sub','br'):
            if m[0].startswith('</'):
                return f'</{name}>'
            if name == 'table':
                return '<table class="usc-table">'
            attrs = ''
            if name in ('td','th'):
                for field,value in re.findall(r'(colspan|rowspan)="(\d+)"',m[0],re.I):
                    attrs += f' {field.lower()}="{value}"'
            return f'<{name}{attrs}>'
        return ''

    def piece(s):
        return ''.join(tag(m) if (m:=re.fullmatch(r'</?(\w+)[^>]*>', part)) else html.escape(html.unescape(part))
                       for part in re.split(r'(<[^>]+>)',s))

    out = []
    start = 0
    for m in re.finditer(r'<a href="/laws/statutes\.php\?statute=([\d.,-]+)">(.*?)</a>',raw,re.S):
        out.append(piece(raw[start:m.start()]))
        key = m[1]
        text = piece(m[2])
        if key in have and plain(text) == key:
            text = f'<a href="#/code/{have[key]}/{key}">{text}</a>'
        out.append(text)
        start = m.end()
    out.append(piece(raw[start:]))
    return re.sub(r'\s+', ' ', ''.join(out)).strip()


def section(key, heading, body, src, have):
    sec = dict(n=key+'.', h=heading, b=[])
    if src:
        sec['src'] = html.escape(src)
    path = []
    paragraphs = re.findall(r'<p\b[^>]*>(.*?)</p>',body,re.S)
    if not paragraphs and plain(body):
        paragraphs = [body.strip().removeprefix('<br>').strip()]
    for raw in paragraphs:
        text = inline(raw,have)
        if not text:
            continue
        label = re.match(r'^(?:\([a-zA-Z0-9]+\))+',text)
        sub = ''
        if label:
            # Preserve a combined (1)(a)(i) path and continue it for sibling paragraphs.
            for sym in re.findall(r'\((\w+)\)',label[0]):
                if sym.isdigit():
                    depth = 0
                elif sym.isupper():
                    depth = 3
                elif (len(path) >= 2 and re.fullmatch('[ivxl]+', sym)
                      and not (len(sym) == len(path[1]) == 1 and ord(sym) == ord(path[1])+1)):
                    depth = 2
                else:
                    depth = 1
                path = path[:depth]+[sym]
            sub = '/'.join(path)
            text = '<span class="usc-num">'+label[0]+'</span>'+text[label.end():]
        sec['b'].append([max(0,len(path)-1) if sub else 0,sub,text])
    status = re.match(r'^(Repealed|Transferred|Omitted|Reserved|Renumbered|Expired|Act, expired|Expiration of act|Deleted|Unconstitutional)\b',heading,re.I)
    if not sec['b'] and status:
        sec['st'] = 'expired' if 'expir' in status[1].lower() else status[1].lower()
        if sec['st'] == 'unconstitutional':
            sec['st'] = 'Unconstitutional (Nebraska Legislature)'
        if sec['st'] == 'transferred':
            sec['b'] = [[0,'',re.sub(r'\b\d+-[\d,]+(?:\.\d+)*',lambda m:
                f'<a href="#/code/{have[m[0]]}/{m[0]}">{m[0]}</a>' if m[0] in have else m[0],html.escape(heading))]]
    elif not sec['b'] or ''.join(plain(body).split()) != ''.join(plain(b[2]).replace(' ','') for b in sec['b']):
        print('Source only',key,heading[:55])
        sec.update(st='Source only', b=[[0,'',f'<a href="{HOST}statutes.php?statute={key}">Read the original section at the Nebraska Legislature</a>']])
    if not sec.get('st'):
        for kind,stamp in re.findall(r'(Effective|Termination) Date: ([A-Z][a-z]+ \d{1,2}, \d{4})',src):
            when = datetime.strptime(stamp,'%B %d, %Y').date()
            if kind == 'Effective' and when > date.today():
                sec['st'] = 'Effective '+stamp
            if kind == 'Termination' and when <= date.today():
                sec['st'] = 'Terminated '+stamp
    return sec


def build_ne():
    from build_state_codes import U, write_jur, or_case
    chapters = index()
    retrieved = datetime.fromtimestamp(max((ROOT/(c+'.html')).stat().st_mtime for c in chapters)).date()
    have = {}
    for c in chapters:
        for k,_,_,_ in sections(c):
            if k in have:
                raise ValueError('Duplicate '+k)
            have[k] = 'ne'+c
    titles = []
    for c,name in chapters.items():
        tk = 'ne'+c
        name = or_case(name)
        groups, items = {}, []
        for key,h,body,src in sections(c):
            sec = section(key,h,body,src,have)
            number = key.split('-')[1].split('.')[0]
            article = number.split(',')[0] if ',' in number else number[:-2]
            groups.setdefault(article,[]).append([key,h,sec.get('st',''),0])
            items.append((key,sec))
        tree = [['article',a,'',kids] for a,kids in groups.items()]
        write_jur(tk,tree,items)
        U.write_js(str(Path(U.OUT)/f't{tk}.js'), 'USC_T', dict(t=tk,h=name,pos=True,tree=tree),tk)
        titles.append(dict(t=tk,num=c,h=name,n=len(items),live=sum('st' not in s for _,s in items)))
    print('Nebraska',len(titles),len(have),sum(t['live'] for t in titles))
    return dict(name='Nebraska Revised Statutes',short='Neb. Rev. Stat.',tl='Chapter',cite='Neb. Rev. Stat. \u00a7',
                home=HOME,sec=HOST+'statutes.php?statute={k}',ex='84-712',through='',textOnly=True,titles=titles,
                law=f'Nebraska Legislature, retrieved {retrieved:%B} {retrieved.day}, {retrieved.year}',
                src='Nebraska Legislature. Statutory text and source credits from the printable chapters, without case annotations. The Legislature recommends checking the printed official publication. The separate Uniform Commercial Code and appendix are excluded.'), []


if __name__ == '__main__' and '--fetch' in sys.argv:
    fetch()
