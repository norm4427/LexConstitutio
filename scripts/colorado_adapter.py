"""Colorado statutory text from the General Assembly XML export, CSDATA20260813.

Run python scripts/build_state_codes.py co.  The input is a local copy obtained
through OLLS's statutory data request. Leave the original ZIP intact. Its 185
malformed self-closing br and col tags are corrected in the XML working copy.
Only statutory titles are read, excluding ancillary publications and notes.
"""
import html
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

ARCHIVE = (Path(__file__).resolve().parents[2] / 'Statutes Data' / 'Colorado'
           / 'CSDATA20260813-xml-working-copy.zip')
HOME = 'https://content.leg.colorado.gov/agencies/office-legislative-legal-services/colorado-revised-statutes-data'
KINDS = {'DIVISION': 'division', 'DIVISION_PART': 'subdivision', 'ARTICLE': 'article',
         'ARTICLE_PART': 'part', 'ARTICLE_SUBPART': 'subpart'}
KEEP = {'b', 'em', 'i', 'u', 'sub', 'sup', 'table', 'thead', 'tbody', 'tr', 'th', 'td',
        'math', 'mrow', 'msup', 'mfrac', 'mi', 'mo', 'mn'}
# Inline effective-date notices sometimes share a paragraph with operative text.
# Keep dates as metadata, excluding the wording of the editorial notes.
NOTICE = re.compile(r"\[(?:\s|</?(?:em|b|i)>)*Editor['’]s note:.*?\]", re.S | re.I)
DATE = re.compile(r'\beffective (until )?([A-Z][a-z]+ \d{1,2}, \d{4})\.?$', re.I)


def plain(el):
    return ' '.join(''.join(el.itertext()).split()) if el is not None else ''


def timing(m):
    text = re.sub('<[^>]+>', '', m[0])[1:-1].strip()
    date = DATE.search(text)
    if date:
        scope = 'Introductory text effective' if 'introductory' in text.lower() else 'Effective'
        return '[' + scope + ' ' + (date[1] or '') + date[2] + '] '
    if 'compact' in text and 'part 18' in text:
        return '[Check the effective date under § 24-60-1802, article IX, and § 24-60-1804.] '
    return '[Check applicability and timing in the state publication.] '


def markup(node):
    tag = node.tag.split('}')[-1]
    if tag == 'annotation':  # alternate MathML encoding
        return ''
    if tag in ('br', 'hr', 'bl'):
        return '<br>'
    if tag == 't':
        return ' '
    content = html.escape(node.text or '', quote=False) + ''.join(
        markup(child) + html.escape(child.tail or '', quote=False) for child in node)
    if tag == 'p' and content:
        return content + '<br>'
    if tag not in KEEP:
        return content
    attrs = ''.join(f' {key}="{value}"' for key, value in node.items()
                    if key in ('rowspan', 'colspan') and value.isdigit())
    return f'<{tag}{attrs}>{content}</{tag}>'


def blocks(node, depth=0):
    # The outer wrapper of (1)(a) can lack a label. The child then prints
    # both labels. The XML citation always supplies the full subsection path.
    anchor = '/'.join(re.findall(r'\(([^()]*)\)', node.findtext('citation', '')))
    prefix = ''
    if depth:
        label = plain(node.find('label'))
        if label:
            prefix = '<b class="usc-num">' + html.escape(label) + '</b> '
        head = plain(node.find('headnote')) or plain(node.find('heading'))
        if head:
            prefix += '<b>' + html.escape(head) + '</b> '
    for child in node.findall('content/*'):
        value = markup(child).removesuffix('<br>').strip()
        value = NOTICE.sub(timing, value)
        if value:
            yield [depth, anchor, (prefix + value).strip()]
            prefix, anchor = '', ''
    if prefix:
        yield [depth, anchor, prefix.strip()]
    for sub in node.findall('childNodes/node' if depth else 'sectionChildNodes/subsectionNode'):
        yield from blocks(sub, depth + 1)


def section(node):
    key = node.findtext('citation').strip().rstrip('.')
    heading = plain(node.find('headnote'))
    data = {'n': f'§ {key}.', 'h': heading, 'b': list(blocks(node))}
    if not data['b']:
        status = re.search(r'\((Repealed|Deleted|Reserved|Transferred|Expired|Renumbered|Relocated)\b', heading, re.I)
        if not status:
            raise ValueError(f'Colorado {key} lacks both text and disposition')
        data['st'] = status[1].lower()
        data['b'] = [[0, '', html.escape(heading)]]
    return key, data


def combine(key, versions):
    if len(versions) == 1:
        return versions[0]
    # Separate versions can be in different parts of the same title. Preserve
    # every printed text under the single address used by the citation reader.
    out = []
    for i, sec in enumerate(versions, 1):
        title = f'Version {i} of {len(versions)} · ' + sec['h']
        out.append([0, '', '<b>' + html.escape(title) + '</b>'])
        out.extend(sec['b'])
    heading = ' / '.join(dict.fromkeys(sec['h'] for sec in versions))
    return {'n': f'§ {key}.', 'h': heading, 'b': out}


def outline(parent, versions, title):
    result = []
    for node in parent.findall('childNodes/node'):
        kind = node.findtext('nodeType')
        if kind == 'SECTION':
            key, sec = section(node)
            if key.split('-', 1)[0] != title:
                raise ValueError(f'Colorado section {key} outside title {title}')
            if not versions[key]:
                result.append([key, sec['h'], sec.get('st', ''), 0])
            versions[key].append(sec)
            continue
        children = outline(node, versions, title)
        if children:
            name = plain(node.find('heading'))
            match = re.match(r'^(?:ARTICLE|PART|SUBPART)\s+([A-Z\d.]+)(?:\s+|$)', name)
            number = match[1] if match else ''
            result.append([KINDS[kind], number, name[match.end():] if match else name, children])
    return result


def update_headings(tree, sections):
    for leaf in tree:
        if isinstance(leaf[3], list):
            update_headings(leaf[3], sections)
        else:
            leaf[1] = sections[leaf[0]]['h']


def build():
    from build_state_codes import U, write_jur, or_case
    titles, chmap = [], {}
    groups = defaultdict(list)
    total = 0
    with ZipFile(ARCHIVE) as z:
        for path in sorted(z.namelist()):
            m = re.fullmatch(r'TITLES/title(\d+(?:\.\d+)?)[ab]?\.xml', path)
            if m:
                groups[m[1].lstrip('0')].append(path)
        if sum(map(len, groups.values())) != 47:
            raise ValueError('Expected 47 title files in the August 2026 release')
        for number in sorted(groups, key=float):
            key = 'co' + number
            chmap[number] = key
            versions, tree = defaultdict(list), []
            for path in groups[number]:  # Title 24 spans two files
                with z.open(path) as stream:
                    root = ET.parse(stream).getroot()
                if root.findtext('citation') != number:
                    raise ValueError(f'Incorrect title in {path}')
                title = or_case(plain(root.find('content')))
                tree.extend(outline(root, versions, number))
                del root
            total += sum(map(len, versions.values()))
            sections = {k: combine(k, variants) for k, variants in versions.items()}
            update_headings(tree, sections)
            write_jur(key, tree, list(sections.items()))
            U.write_js(str(Path(U.OUT) / f't{key}.js'), 'USC_T',
                       {'t': key, 'h': title, 'pos': True, 'tree': tree}, key)
            titles.append({'t': key, 'num': number, 'h': title, 'n': len(sections),
                           'live': sum(not s.get('st') for s in sections.values())})
    if total != 35788 or sum(t['n'] for t in titles) != 35773:
        raise ValueError('Unexpected section or version count in the August 2026 release')
    print(f'Colorado: {total} printed sections in {len(titles)} titles, 35,773 distinct citations', flush=True)
    return {'name': 'Colorado Revised Statutes', 'short': 'Colo. Rev. Stat.', 'cite': 'Colo. Rev. Stat. §',
            'ex': '1-1-101', 'through': '', 'textOnly': True, 'home': HOME,
            'law': 'Unofficial edition from the August 13, 2026 statutory data export',
            'src': 'Unofficial publication of the Colorado Revised Statutes. Statutory text from the Colorado General Assembly, '
                   'Office of Legislative Legal Services, CSDATA20260813. Source notes and annotations are omitted. '
                   'Dates in brackets identify effective dates where available. Check the state publication for applicability and later changes.',
            'titles': titles, 'chmap': chmap}, []
