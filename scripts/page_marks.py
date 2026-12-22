"""Take the Supreme Court Reporter's page numbers out of opinions paged by the U.S. Reports.

The Caselaw Access Project's text of about 2012 to 2016 marks both reporters' pages in one list ("749", "750", "2683", "751"), so a
passage after "2683" was shown, and cited, as page 2683 of a case that runs from 744 to 815. A mark is kept only when it fits the
case: from its first page to 400 pages on (600 in the older volumes). Reprints of the early reports carry their own paging (12 U.S. 229 marked 155 to 160), which goes for the same reason. Only the page lists change, never the text.

    python scripts/page_marks.py <folder of opinion files> [--write]
"""
import glob, json, os, re, sys


def fix(d):
    """removes the misplaced marks from one opinion file's data; returns how many"""
    m = re.match(r'(\d+) U\.S\. (\d+)$', str(d.get('cite') or ''))
    if not m:
        return 0
    first, most = int(m.group(2)), 400 if int(m.group(1)) > 500 else 600      # the Telephone Cases run from 126 U.S. 1 to 584
    n = 0
    for o in d.get('ops') or []:
        for p in o.get('p') or []:
            if len(p) < 2 or not p[1]:
                continue
            keep = [x for x in p[1] if not str(x[1]).isdigit() or first <= int(x[1]) <= first + most]
            n += len(p[1]) - len(keep)
            p[1] = keep
    return n


def main():
    files = sorted(glob.glob(os.path.join(sys.argv[1], '*.js')))
    done = marks = 0
    for f in files:
        s = open(f, encoding='utf-8').read()
        m = re.search(r'window\.OPINIONS\["[^"]+"\]\s*=\s*', s)
        if not m:
            continue
        d = json.loads(s[m.end():].rstrip().rstrip(';'))
        n = fix(d)
        if n:
            done, marks = done + 1, marks + n
            if '--write' in sys.argv:
                with open(f, 'w', encoding='utf-8', newline='\n') as out:
                    out.write(s[:m.end()] + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ';')
    print(done, 'of', len(files), 'files,', marks, 'page marks taken out')


if __name__ == '__main__':
    main()
