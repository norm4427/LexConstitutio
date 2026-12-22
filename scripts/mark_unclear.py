"""Mark library passages whose scan cannot be read: a third entry 1 in the chapter's paragraph (["p", text, 1]).

The reader greys them and says the scan is unclear (docs/app.js), and the word search leaves them out (build_word_search.py). Only the
works listed here are marked, because the check (text_check.py) also stops at tables, abbreviations and quoted Latin in the others;
look at a sample before adding one.

    python scripts/mark_unclear.py [--dry]        after a library build, before build_word_search.py
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from text_check import is_garbled  # noqa: E402

WORKS = ('annals-1', 'spirit-of-laws', 'elliot-debates', 'kent-commentaries-1', 'reconstruction-congress')


def main():
    n = 0
    for w in WORKS:
        k = 0
        for path in glob.glob(f'site-data/lib/{w}-*.js'):
            with open(path, encoding='utf-8', newline='') as f:
                s = f.read()
            m = re.search(r'LIB_CHS\["([^"]+)"\]=', s)
            if not m or not re.fullmatch(re.escape(w) + r'-\d+', m[1]):
                continue
            d, end = json.JSONDecoder().raw_decode(s, m.end())
            new = [x[:2] + ([1] if x[0] == 'p' and is_garbled(x[1]) else []) for x in d['b']]
            k += sum(len(x) > 2 for x in new)
            if new != d['b'] and '--dry' not in sys.argv:
                d['b'] = new
                with open(path, 'w', encoding='utf-8', newline='') as f:
                    f.write(s[:m.end()] + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + s[end:])
        print(w, k, 'passages marked')
        n += k
    print(n, 'in all')


if __name__ == '__main__':
    main()
