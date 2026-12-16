"""Historical statute snapshots. Read local UniCourt/Public.Resource.Org releases only.

Run with build_state_codes.py ar ms tn. Omit commentary, history, annotations
and constitutions. Preserve date qualifications and distinct printed versions.
"""
import hashlib
import html
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[2] / 'Statutes Data'
# Folder, title, citation, printed example, historical release, date, title files.
CODES = {
    'ar': ('Arkansas', 'Arkansas Code of 1987', 'Ark. Code Ann.', '5-1-101', 78, 'November 6, 2020', 28),
    'ms': ('Mississippi', 'Mississippi Code of 1972', 'Miss. Code Ann.', '1-1-101', 78, 'July 8, 2020', 50),
    'tn': ('Tennessee', 'Tennessee Code', 'Tenn. Code Ann.', '1-1-101', 76, 'May 21, 2021', 68),
}
HEADING = re.compile(r'<h([123])\b[^>]*>(.*?)</h\1>', re.S)
SECTION = re.compile(r'^(?:§+\s*)?(\d+[A-Za-z]?-(\d+[A-Za-z]?)-\d+(?:\.\d+)*[A-Za-z]?)(?=[.\s,—]|$)')
STATUS = re.compile(r'^\[?(deleted|repealed|reserved|transferred|renumbered|obsolete|superseded|expired|terminated|unconstitutional|omitted)(?:[.\]]| by implication|$)', re.I)
NOTE = re.compile(
    r"^(?:(?:Publisher|Editor|Compiler)['’]s Notes?|A\.C\.R\.C\. Notes|History Acts|Joint Legislative Committee Note|"
    r"Cross[- ]References?|Textbooks|Effective Dates?|Law Reviews?|Attorney General Opinions?|"
    r"Collateral References|Code Commission Notes|Judicial Decisions|Amendment Notes?|Research References|Notes to Decisions)\b[.:]?",
    re.I)
TN_HISTORY = re.compile(r'^(?:(?:Pub(?:lic)?\.?\s+)?Acts(?:\s+of)?\s+\d{4}|Code,?\s+\d{4}|T\.C\.A\.|Shan\.|C\.S\.A\.|C\. Supp\.|Impl\. am\.|Const\. \d{4},)')
BREAK = re.compile(r'<nav\b|<h[45]\b(?![^>]*id="[^"]*a[IVXLCDM]+")')
TOKEN = re.compile(r'</?(?:p|ol|li|br|h4)\b[^>]*>', re.I)
TAG = re.compile(r'<[^>]+>')


def plain(s):
    return ' '.join(html.unescape(TAG.sub(' ', s)).split())


def ms79(source):
    # The converted document uses unmarked paragraphs for the provisions of
    # title 79. Promote only exact matches with that file's section navigation.
    nav = {}
    for item in re.findall(r'<li [^>]*snav[^>]*>(.*?)</li>', source, re.S):
        name = plain(item)
        nav[name.replace(' ', '')] = name
    seen = set()

    def promote(m):
        label = plain(m[0]).replace(' ', '')
        if label not in nav:
            return m[0]
        seen.add(label)
        return '<h3>' + html.escape(nav[label]) + '</h3>'

    source = re.sub(r'<p>\s*§+.*?</p>', promote, source, flags=re.S)
    if not nav or seen != nav.keys():
        raise ValueError('Mississippi title 79 outline mismatch')
    return source


def body(st, source):
    """Use provision boundaries, then stop at the first history or notes line."""
    stop = BREAK.search(source)
    if stop:
        source = source[:stop.start()]
    levels, blocks = [], []
    label = ''
    pos = 0
    for m in TOKEN.finditer(source + '<p>'):
        text = plain(source[pos:m.start()])
        pos = m.end()
        if text:
            if NOTE.match(text) or text.startswith(('History.', 'HISTORY:')) or (st == 'tn' and TN_HISTORY.match(text)):
                break
        if text or label:
            path = '/'.join(level[1] for level in levels) if label and all(level[1] for level in levels) else ''
            prefix = f'<b class="usc-num">({label})</b> ' if label else ''
            blocks.append([len(levels), path, prefix + html.escape(text)])
            label = ''
        tag = m[0]
        if tag.startswith('<ol'):
            kind = re.search(r'type="(.)"', tag)
            levels.append(['', '', kind[1] if kind else 'a' if 'alpha' in tag else '1'])
        elif tag == '</ol>' and levels:
            levels.pop()
        elif tag.startswith('<li') and levels:
            # These converted lists encode the original labels in the HTML
            # ids, including restarts and nonconsecutive subsection numbers.
            aid = re.search(r'id="([^"]+)"', tag)
            if aid:
                prefix = levels[-2][0] if len(levels) > 1 else ''
                suffix = aid[1][len(prefix):] if prefix and aid[1].startswith(prefix) else re.sub(r'^.*ol\d', '', aid[1])
                # Some ids carry a preceding child's path (ol11d2 for (2)),
                # others drop the parent (ol1a2ii for (a)(2)(A)(ii)).
                pattern = {'1': r'\d+', 'a': '[a-z]+', 'A': '[A-Z]+',
                           'i': '[ivxlcdm]+', 'I': '[IVXLCDM]+'}[levels[-1][2]]
                if n := re.search(pattern + '$', suffix):
                    suffix = n[0]
                if re.fullmatch(r'[A-Za-z0-9]{1,6}', suffix):
                    label = suffix
                levels[-1][:2] = [aid[1], label]
    return blocks


def parse_title(st, num, source, stats):
    if st == 'ms' and num == '79':
        source = ms79(source)
    title, chapters, versions = '', {}, defaultdict(list)
    headings = list(HEADING.finditer(source))
    for i, m in enumerate(headings):
        level, heading = m[1], plain(m[2])
        if level == '1':
            title = re.sub(r'^Title\s+\d+\.?\s*', '', heading, flags=re.I)
            continue
        if level == '2':
            chapter = re.match(r'^Chapter\s+(\d+[A-Za-z]?)\.?\s+(.+)', heading, re.I)
            if chapter:
                chapters[chapter[1]] = chapter[2]
            continue
        match = SECTION.match(heading)
        if not match or match[1].split('-')[0] != num:
            continue
        key = match[1]
        h = heading[match.end():].lstrip('. ')
        status = STATUS.match(re.sub(r'^(?:through |and |[,—]\s*)[\dA-Za-z.–-]+\.?\s+', '', h))
        end = headings[i + 1].start() if i + 1 < len(headings) else len(source)
        blocks = [] if status else body(st, source[m.end():end])
        state = status[1].lower() if status else ''
        if st == 'ms' and blocks:
            if blocks[0][2].startswith('Repealed by Laws'):
                blocks, state = [], 'repealed'
                h = h or 'Repealed.'
            elif len(blocks) > 1 and blocks[0][2].startswith('[Repealed effective') and blocks[1][2].startswith('Repealed by Laws'):
                blocks, state = blocks[:1], 'repealed'
        version = h, state, blocks
        if version not in versions[key]:
            versions[key].append(version)
    groups, sections = {}, []
    for key, variants in versions.items():
        chapter = key.split('-')[1]
        heading, status, blocks = variants[0]
        if len(variants) > 1:
            stats['multiple'] += 1
            blocks = []
            status = ''
            for i, (head, _, text) in enumerate(variants, 1):
                blocks.append([0, '', f'<b>Version {i}</b> · {html.escape(head)}'])
                blocks.extend(text)
        sec = {'h': heading, 'n': f'§ {key}.', 'b': blocks}
        if status:
            sec['st'] = status
            stats[status] += 1
        if not blocks:
            if not status:
                stats['unavailable'] += 1
                sec['st'] = 'text unavailable'
            sec['b'] = [[0, '', html.escape(heading if status else 'Text unavailable in this historical edition.')]]
        groups.setdefault(chapter, []).append([key, heading, sec.get('st', ''), 0])
        sections.append((key, sec))
    tree = [['chapter', ch, chapters.get(ch, ''), leaves] for ch, leaves in groups.items()]
    return title, tree, sections


def ms_family_support(root, heading):
    """The 2020 document gives only the enactment citation for § 93-25-303."""
    folder = root.parent / 'Legislature'
    history = (folder / 'SB2301.xml').read_bytes()
    bill = (folder / 'SB2301SG.htm').read_bytes()
    if (hashlib.sha256(history).hexdigest() != 'ba5bc3e0bd39847f2e5aa5895eed79c4066a935d0cd90c3726e887b807713534'
            or hashlib.sha256(bill).hexdigest() != 'ee2d6c0cd757ca4dd96bcad749ac880270157b27f5195831259252ef225c5d70'):
        raise ValueError('Check Mississippi 2015 SB 2301 source files')
    record = ET.fromstring(history)
    if (record.findtext('.//CHAPNUM', '').strip() != '367'
            or record.findtext('.//EFFECTIVEDATE') != 'July 1, 2015'
            or not record.findtext('.//CURRENT_OTHER', '').endswith('/SB2301SG.htm')
            or not any('Approved by Governor' in a.text for a in record.iter('ACT_DESC') if a.text)):
        raise ValueError('Mississippi 2015 chapter 367 action history mismatch')
    rows = [plain(p) for p in re.findall(r'<p\b[^>]*>(.*?)</p>', bill.decode('cp1252'), re.S)]
    prefix = '93-25-303. ' + heading + ' '
    i, = [i for i, row in enumerate(rows) if row.startswith(prefix)]
    if not rows[i-1].startswith('93-25-302. ') or not rows[i+3].startswith('93-25-304. '):
        raise ValueError('Check boundaries for Mississippi § 93-25-303')
    blocks = [[0, '', html.escape(rows[i][len(prefix):])]]
    for n in ('1', '2'):
        label = f'({n}) '
        para = rows[i+int(n)]
        if not para.startswith(label):
            raise ValueError(para[:45])
        blocks.append([1, n, f'<b class="usc-num">({n})</b> ' + html.escape(para[len(label):])])
    return blocks


def history_first(root, release, lines, key, sec, credit):
    """Six reviewed entries start with history, unlike ordinary text-first sections."""
    compacts = {'3-7-1': 78, '47-7-71': 16, '49-21-1': 44, '83-69-1': 166}
    ms = root.parent.name == 'Mississippi' and release == 78
    tn = root.parent.name == 'Tennessee' and release == 76
    if not ((ms and (key in compacts or key == '93-25-303')) or (tn and key == '67-3-1004')):
        return None
    caption = ('§ ' if ms else '') + key + '. ' + sec['h']
    i, = [i for i, line in enumerate(lines[:-1]) if line == caption and lines[i+1] == 'History']
    history = lines[i+2]
    end = lines.index('Annotations', i+3)
    if key in compacts:
        # The introductory enactment and first article can precede the first
        # "Text" marker. Each later article may also have its own marker.
        rows = [s for s in lines[i+3:end] if s not in ('', 'Text')]
        if (not history.startswith('HISTORY: ') or len(rows) != compacts[key]
                or any(not s or SECTION.match(s) or NOTE.match(s) or s.startswith('History') for s in rows)):
            raise ValueError(f'Check compact boundaries for {key}')
        sec['b'] = [[0, '', html.escape(s)] for s in rows]
        sec['src'] = credit
        return ''
    if end != i+3:
        raise ValueError(f'Unexpected text after history for {key}')
    if ms and history == 'HISTORY: Laws, 2015, ch. 367, § 1, eff from and after July 1, 2015.':
        sec['b'] = ms_family_support(root, sec['h'])
        sec['src'] = ('Mississippi Laws 2015, ch. 367, § 1. '
                      '<a href="https://billstatus.ls.state.ms.us/documents/2015/html/SB/2300-2399/SB2301SG.htm" '
                      'target="_blank" rel="noopener">Senate Bill 2301</a>, effective July 1, 2015.')
        return ''
    if tn and history.endswith('repealed by Acts 2017, ch. 181, § 24, effective July 1, 2017.'):
        sec['b'] = [[0, '', 'Repealed by Acts 2017, ch. 181, § 24, effective July 1, 2017.']]
        sec['src'] = credit
        return 'repealed'
    raise ValueError(f'Unexpected history for {key}')


def restore(root, manifest, filename, release, tree, sections, stats):
    """Recover only an exact heading followed by a bounded statutory text block."""
    wanted = {key: sec for key, sec in sections if sec.get('st') == 'text unavailable'}
    if not wanted or filename not in manifest:
        return
    source = manifest[filename]
    if f'/release{release}.' not in source['url'] or not source['url'].endswith('/' + filename):
        raise ValueError(filename)
    path = root / filename
    if hashlib.sha256(path.read_bytes()).hexdigest() != source['sha256']:
        raise ValueError(path)
    with zipfile.ZipFile(path) as z:
        doc = ET.fromstring(z.read('content.xml')).find('.//{*}body/{*}text')
    def paragraph(row):
        if row.tag.split('}')[-1] not in ('p', 'h'):
            return None
        for child in row.iter():
            tag = child.tag.split('}')[-1]
            if tag in ('s', 'tab', 'line-break'):
                child.text = ' '
            elif tag not in ('p', 'h', 'span', 'a', 'bookmark-start', 'bookmark-end', 'soft-page-break'):
                return None
        return ' '.join(''.join(row.itertext()).split())
    lines = [paragraph(p) for p in doc]
    found = defaultdict(list)
    for i, line in enumerate(lines[:-2]):
        if lines[i+1] != 'Text' or not line:
            continue
        m = SECTION.match(line)
        if not m or m[1] not in wanted:
            continue
        key = m[1]
        found[key].append(None)
        heading = line[m.end():].lstrip('. ')
        # "Lands not transferred" is an ordinary heading, not a transfer notice.
        if heading != wanted[key]['h']:
            continue
        body = []
        for j in range(i+2, len(lines)):
            text = lines[j]
            if text == 'History':
                if body:
                    found[key][-1] = body
                break
            if text is None or text in ('Text', 'Annotations') or NOTE.match(text) or SECTION.match(text):
                break
            if text:
                text = text.replace("[For contingent amendment, see the Compiler's Notes.]",
                                    "[Contingent amendment. Verify applicability in the printed edition.]")
                text = text.replace("[Effective December 1, 2002, if contingency met. See the Compiler's Notes.]",
                                    "[Contingent effective date, December 1, 2002.]")
                body.append([0, '', html.escape(text)])
    credit = f'Public.Resource.Org, release {release}, {html.escape(filename)}.'
    for _, _, _, leaves in tree:
        for leaf in leaves:
            key = leaf[0]
            rows = found.get(key)
            if key in wanted and not rows:
                sec = wanted[key]
                reviewed = history_first(root, release, lines, key, sec, credit)
                if reviewed is not None:
                    leaf[2] = reviewed
                    if reviewed:
                        sec['st'] = reviewed
                    else:
                        del sec['st']
                    stats['unavailable'] -= 1
                    stats['status notices' if reviewed else 'recovered'] += 1
                    continue
                # Preserve explicit status notices, including the effective date
                # printed in the heading. Never infer a repeal from a missing body.
                notice = re.search(r'\[(Removed|Abolished|Expired|Transferred(?: and repealed)?|Repealed(?: or transferred| effective January 1, 2020)?)\.?\]$', sec['h'])
                status = notice[1].lower() if notice else ''
                if re.fullmatch(r'Renumbered § [\w.-]+\.', sec['h']):
                    status = 'renumbered'
                if status:
                    leaf[2] = sec['st'] = status
                    sec['b'] = [[0, '', html.escape(sec['h'])]]
                    stats['unavailable'] -= 1
                    stats['status notices'] += 1
            if not rows or len(rows) != 1 or not rows[0]:
                continue
            sec = wanted[key]
            sec['b'] = rows[0]
            sec['src'] = credit
            del sec['st']
            leaf[2] = ''
            stats['unavailable'] -= 1
            stats['recovered'] += 1


def build(st):
    from build_state_codes import U, write_jur
    folder, name, short, example, release, date, count = CODES[st]
    root = BASE / folder / 'PublicResource'
    manifest = json.loads((root / 'odt-sources.json').read_text(encoding='utf-8'))
    archive, = root.glob(f'cic-code-{st}-*.zip')
    info = json.loads((root / 'archive.json').read_text(encoding='utf-8'))
    if hashlib.sha256(archive.read_bytes()).hexdigest() != info['sha256']:
        raise ValueError(f'Unexpected archive digest for {folder}')
    titles, chmap, stats = [], {}, Counter()
    with zipfile.ZipFile(archive) as z:
        for path in sorted(z.namelist()):
            m = re.search(rf'/r{release}/gov\.{st}\.\w+\.title\.(\d+)\.html$', path)
            if not m:
                continue
            num = str(int(m[1]))
            tk = st + num
            title, tree, sections = parse_title(st, num, z.read(path).decode('utf-8'), stats)
            if not title or not sections or num in chmap:
                raise ValueError(f'Invalid {st} title {num}')
            chmap[num] = tk
            restore(root, manifest, Path(path).stem + '.odt', release, tree, sections, stats)
            write_jur(tk, tree, sections)
            U.write_js(str(Path(U.OUT) / f't{tk}.js'), 'USC_T',
                       {'t': tk, 'h': title, 'pos': True, 'tree': tree}, tk)
            titles.append({'t': tk, 'num': num, 'h': title, 'n': len(sections),
                           'live': sum(1 for _, s in sections if not s.get('st'))})
    if len(titles) != count:
        raise ValueError(f'{folder} expected {count} titles, got {len(titles)}')
    print(st, sum(t['n'] for t in titles), 'sections', dict(stats), flush=True)
    supplement = ' Section 93-25-303 comes from the Mississippi Legislature’s 2015 enactment.' if st == 'ms' else ''
    gaps = f' Text unavailable for {stats["unavailable"]:,} entries.' if stats['unavailable'] else ''
    return {'name': f'{name} (historical, {date[-4:]})', 'short': short, 'cite': short + ' §',
            'historical': True, 'textOnly': True, 'edition': date, 'ex': example, 'through': '',
            'law': f'Historical edition · Release {release}, {date}. Later changes are not included.',
            'src': f'{name}, historical release {release} dated {date}. Statutory text from Public.Resource.Org, '
                   f'converted to HTML by UniCourt (github.com/UniCourt/cic-code-{st}), '
                   f'with missing text restored from the matching Public.Resource.Org documents.{supplement} '
                   f'This unofficial historical copy omits annotations.{gaps} '
                   'Check the current law before relying on it.',
            'home': f'https://github.com/UniCourt/cic-code-{st}', 'chmap': chmap, 'titles': titles}, []
