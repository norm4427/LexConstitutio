"""Insert verified Hawaii and Montana sections into the October statute trees."""
from hashlib import sha256
import html
import json
import re

from tocqueville_adapter import DATA, blocks, hist_rows

HAWAII = 'https://data.capitol.hawaii.gov/hrscurrent/'
MONTANA = 'https://mca.legmt.gov/bills/mca/'
INITIATIVE = 'https://sosmt.gov/wp-content/uploads/wpfd/preview_files/I-194%28d4249530242056d948420c5212f6f750%29.pdf#page=7'


def plain(s):
    return ' '.join(html.unescape(re.sub('<[^>]*>', '', s)).split())


def archive(folder):
    root = DATA.parent / folder
    if not (root / 'DONE').is_file():
        raise ValueError('Incomplete archive: ' + folder)
    files = {}
    for line in (root / 'manifest.jsonl').read_text(encoding='utf8').splitlines():
        item = json.loads(line)
        if item['url'] in files:
            raise ValueError(item['url'])
        files[item['url']] = item

    def page(url):
        f = files[url]
        raw = (root / f['path']).read_bytes()
        if sha256(raw).hexdigest() != f['sha256']:
            raise ValueError(url)
        return ' '.join(raw.decode('utf-8-sig').split())
    return page


def section(key, heading, rows, history, url, label):
    body = blocks(rows, None, False, join=False)
    if not body or plain(' '.join(b[2] for b in body)).replace(' ', '') != ''.join(rows).replace(' ', ''):
        raise ValueError('Text mismatch for ' + key)
    link = f'<a href="{url}" target="_blank" rel="noopener">{label}</a>'
    return dict(n=f'§ {key}.', h=heading, b=body, hist=hist_rows(history),
                src=html.escape(history) + ' ' + link)


def insert(tree, parent, key, sec, neighbors=None):
    children = tree.kids[parent]
    if parent not in tree.n or any(c['number'] == key for c in children):
        raise ValueError('Reconcile supplement for ' + key)
    index = len(children)
    if neighbors:
        nums = [c['number'] for c in children]
        index = nums.index(neighbors[0]) + 1
        if nums[index] != neighbors[1]:
            raise ValueError('Check section order for ' + key)
    prefix = 'MCA ' if tree.root == 'us-mt/mca' else 'HRS § '
    node = dict(id=parent + '/section-' + key.lower(), level='section', number=key,
                cite=prefix + key, supplement=sec)
    children.insert(index, node)


def hawaii(tree):
    # The four statutory paragraphs are styled XNotes, also used for editorial
    # material. Require a bold printed number and take only its own paragraph.
    page = archive('Hawaii')
    for key, path, parent, left, right in (
        ('291C-106', 'Vol05_Ch0261-0319/HRS0291C/HRS_0291C-0106.htm', 'chapter-291c/part-x', '291C-105', '291C-107'),
        ('291C-130.5', 'Vol05_Ch0261-0319/HRS0291C/HRS_0291C-0130_0005.htm', 'chapter-291c/part-xii', '291C-130', '291C-131'),
        ('342H-11', 'Vol06_Ch0321-0344/HRS0342H/HRS_0342H-0011.htm', 'chapter-342h/part-i', '342H-10.5', '342H-12'),
        ('461-10.5', 'Vol10_Ch0436-0474/HRS0461/HRS_0461-0010_0005.htm', 'chapter-461', '461-10.2', '461-11'),
    ):
        url = HAWAII + path
        content = page(url).split('<div class="WordSection1">', 1)[1].split('</div>', 1)[0].strip()
        match = re.match(r'<p class="XNotes">\s*<b>(.*?)</b>(.*?)</p>', content.replace('</b><b>', ''))
        caption = re.fullmatch(r'\[?§' + re.escape(key) + r'\]?\s+(.+)\.', plain(match[1])) if match else None
        if not caption:
            raise ValueError(url)
        text = plain(match[2])
        if key == '461-10.5':
            if (caption[1], text) != ('REPEALED', 'L 2013, c 184, §2.'):
                raise ValueError(url)
            body, history = caption[1] + '.', text
        else:
            body, history = re.fullmatch(r'(.+)\s+\[(L .*?)\]', text).groups()
        sec = section(key, caption[1], [body], history, url, 'Hawaii Legislature')
        if key == '461-10.5':
            sec['st'] = 'repealed'
        insert(tree, tree.root + '/' + parent, key, sec, (left, right))


def montana_section(page, key, file):
    title, chapter, part, number = file.split('-')
    url = MONTANA + f'title_{title}/chapter_{chapter}/part_{part}/section_{number}/{file}.html'
    markup = page(url)
    body = markup.split('<div class="section-content">', 1)[1].split('</div>', 1)[0]
    history = plain(markup.split('<div class="history-content">', 1)[1].split('</div>', 1)[0])
    caption = re.search(r'<span class="catchline"><span class="citation">([^<]+)</span>\.&#8195;([^<]+)\.</span>', body)
    if not caption or caption[1] != key or not history.startswith('History: '):
        raise ValueError(url)
    text = body.replace(caption[0], '', 1)
    rows = [plain(p) for p in re.findall(r'<p class="line-indent">(.*?)</p>', text)]
    if plain(text) != ' '.join(rows):
        raise ValueError(url)
    sec = section(key, plain(caption[2]), rows, history, url, 'Montana Legislature')
    if key.startswith('35-31-'):
        if ('CHAPTER 31. ARTIFICIAL PERSONS' not in markup or 'Part 1. Montana Plan Act' not in markup
                or history != f'History: En. Sec. {int(number) // 10}, I.M. No. 194, approved Nov. 3, 2026.'):
            raise ValueError(url)
        sec['editionNote'] = 'Initiative 194 sets January 1, 2027 as the effective date. Check for later developments.'
        sec['src'] += f' · <a href="{INITIATIVE}" target="_blank" rel="noopener">Initiative 194, § 14</a>'
    return sec


def montana(tree):
    page = archive('Montana')
    for article in ('2A', '4A', '9A'):
        parent = tree.root + '/title-30/chapter-' + article.lower() + '/part-4'
        key = '30-' + article + '-404'
        sec = montana_section(page, key, f'0300-00{article}-0040-0040')
        insert(tree, parent, key, sec, (key[:-1] + '3', key[:-1] + '5'))
    title = tree.root + '/title-35'
    chapter = title + '/chapter-31'
    part = chapter + '/part-1'
    if chapter in tree.n or tree.kids[title][-1]['number'] != '30':
        raise ValueError('Reconcile Montana chapter 31 with the new edition')
    for node, parent, level, number, heading in [
            (chapter, title, 'chapter', '31', 'Artificial Persons'),
            (part, chapter, 'part', '1', 'Montana Plan Act')]:
        tree.n[node] = dict(id=node, level=level, number=number, heading=heading)
        tree.kids[parent].append(tree.n[node])
    for i in range(1, 11):
        key = f'35-31-{100+i}'
        sec = montana_section(page, key, f'0350-0310-0010-{10*i:04}')
        insert(tree, part, key, sec)
