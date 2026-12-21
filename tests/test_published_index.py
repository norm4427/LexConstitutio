"""Check published URLs offline. Run after scripts/build_seo.py."""
import json
import re
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_seo import SITE, bucket

DOCS = ROOT / 'docs'


def urls(path):
    return [node.text for node in ET.parse(path).iterfind('.//{*}loc')]


def links(page):
    return set(re.findall(r'href="(/[^"]*/)"', page.read_text(encoding='utf8')))


class PublishedIndex(unittest.TestCase):
    def test_sitemaps_and_html(self):
        listed = set()
        for sitemap in urls(DOCS / 'sitemap.xml'):
            self.assertTrue(sitemap.startswith(SITE + '/sitemaps/'))
            entries = urls(DOCS / sitemap[len(SITE)+1:])
            self.assertLessEqual(len(entries), 50000)
            for url in entries:
                self.assertTrue(url.startswith(SITE + '/') and url.endswith('/'), url)
                self.assertNotIn(url, listed)
                listed.add(url)
        self.assertIn('/browse/', links(DOCS / 'index.html'))
        hub = DOCS / 'browse/index.html'
        paths = set()
        for section in links(hub):
            if section == '/browse/':
                continue
            page = DOCS / section.strip('/') / 'index.html'
            self.assertIn(f'rel="canonical" href="{SITE}{section}"', page.read_text(encoding='utf8'))
            for route in links(page):
                if route.startswith('/browse/'):
                    self.assertTrue((DOCS / route.strip('/') / 'index.html').exists())
                else:
                    self.assertNotIn(route, paths)
                    paths.add(route)
        self.assertEqual(len(paths) + 2, len(listed))
        self.assertEqual({SITE + '/', SITE + '/browse/'} | {SITE + p for p in paths}, listed)

        for kind, folder in [('case', 'c'), ('article', 'a')]:
            for shard in (DOCS / 'data/seo' / folder).glob('*.json'):
                for key, (title, desc, body) in json.loads(shard.read_text(encoding='utf8')).items():
                    self.assertEqual(bucket(key), shard.stem)
                    self.assertTrue(title and desc and '<h1>' in body, key)
                    paths.remove(f'/{kind}/{key}/')
        for path in paths:
            page = DOCS / path.strip('/') / 'index.html'
            content = page.read_text(encoding='utf8')
            self.assertEqual(content.count('rel="canonical"'), 1)
            self.assertIn(f'rel="canonical" href="{SITE}{path}"', content)
            for link in links(page):
                if link.startswith('/case/'):
                    self.assertIn(SITE + link, listed)
