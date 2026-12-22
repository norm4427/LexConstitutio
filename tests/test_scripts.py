"""Every script parses, and none holds a stray control character. Run: python -m unittest tests.test_scripts

A bash heredoc turns "\\b" in a regular expression into a backspace character, which matches nothing and raises no error."""
import ast
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
CONTROL = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]')


class Scripts(unittest.TestCase):
    def test_control_characters(self):
        for folder in ('scripts', 'tests', 'workers', '.github/workflows'):
            for file in sorted((ROOT / folder).rglob('*')):
                if file.suffix in ('.py', '.pl', '.sh', '.ps1', '.js', '.cjs', '.mjs', '.yml', '.toml'):
                    for n, line in enumerate(file.read_text(encoding='utf-8-sig').split('\n'), 1):
                        self.assertIsNone(CONTROL.search(line), f'{file.relative_to(ROOT)}:{n} holds a control character')

    @unittest.skipIf(sys.version_info < (3, 12), 'the scripts are written for Python 3.12')
    def test_parses(self):
        for file in sorted((ROOT / 'scripts').rglob('*.py')):
            with self.subTest(file=file.name):
                ast.parse(file.read_text(encoding='utf-8-sig'))


if __name__ == '__main__':
    unittest.main()
