"""python -m unittest tests.test_publish_small: the published copy's small article files and minified scripts (scripts/publish_small.py)."""
import contextlib, io, json, os, re, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import publish_small as p  # noqa: E402

IDS = [f'hlr-{i}' for i in range(600)] + ['mlr_mich-246', 'é"\\-1', '\U0001d4b3-2']
# what re-writing the JSON would change: spacing, escapes, number forms, key order
REC = '{"t":"%s", "y":1.50,"z":"caf\\u00e9 é \u2028","_x":1,"a":["},\\"b\\":{"]}'


class PublishSmall(unittest.TestCase):
    def setUp(self):
        self.top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.top)
        self.docs = os.path.join(self.top, 'docs')
        art = os.path.join(self.docs, 'data', 'art')
        os.makedirs(art)
        self.recs = {i: REC % n for n, i in enumerate(IDS)}
        for k in range(256):
            rows = [f'{json.dumps(i, ensure_ascii=False)}:{r}' for i, r in self.recs.items() if p.bucket(i)[1:] == format(k, '02x')]
            self.write(f'data/art/{k:02x}.js', f'window.ART_S_{k:02x}={{{",".join(rows)}}};\n')
        self.write('index.html', '<script>\n    // LC_ART: digits\n    window.LC_ART = 2;\n</script>\n')
        self.write('app.js', '/* a note */\nfunction shown(first) {\n  return first + 1;\n}\nconst kept = "é";\n')
        self.write('app.css', '/* a note */\na { color: red; }\n')

    def write(self, name, text):
        with open(os.path.join(self.docs, name), 'w', encoding='utf-8', newline='') as f:
            f.write(text)

    def files(self):
        out = {}
        for d, _, names in os.walk(self.docs):
            for n in names:
                out[os.path.relpath(os.path.join(d, n), self.docs).replace(os.sep, '/')] = p.text(os.path.join(d, n))
        return out

    def run_it(self, esbuild, keep=False):
        """main() with a stand-in for esbuild, so the test needs no network"""
        real = p.minify
        p.minify = lambda docs, work: real(docs, work, esbuild)
        try:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                code = p.main(self.docs, keep, True)
        finally:
            p.minify = real
        self.assertEqual(os.listdir(self.top), ['docs'])      # nothing left beside it
        return code, out.getvalue()

    # copies every file it is given to --outdir, upper-cased, as a stand-in for the real thing
    FAKE = (sys.executable, '-c', 'import os,sys\no=sys.argv[-1].split("=",1)[1];os.mkdir(o)\nfor f in sys.argv[1:]:\n'
            ' if f[0]!="-":open(os.path.join(o,os.path.basename(f)),"w").write(open(f,encoding="utf-8").read().upper().encode("ascii","ignore").decode())')
    BROKEN = (sys.executable, '-c', 'raise SystemExit(1)')

    def test_split(self):
        code, out = self.run_it(self.FAKE)
        self.assertEqual(code, 0, out)
        F = self.files()
        names = [n for n in F if n.startswith('data/art/')]
        self.assertEqual(sorted(names), [f'data/art/{k:03x}.js' for k in range(4096)])
        got = {}
        for n in names:
            for i, r in p.records(os.path.join(self.docs, n)).items():
                self.assertNotIn(i, got)
                self.assertEqual(p.bucket(i) + '.js', n[9:])
                got[i] = r
        self.assertEqual(got, self.recs)      # the text of each record, not only its meaning
        self.assertIn('window.LC_ART = 3;', F['index.html'])
        self.assertTrue(F['app.js'].startswith('/* A NOTE') and F['app.css'].startswith('/* A NOTE'))

    def test_keep(self):
        old = {n: t for n, t in self.files().items() if n.startswith('data/art/')}
        self.assertEqual(self.run_it(self.FAKE, True)[0], 0)
        F = self.files()
        self.assertEqual({n: F.get(n) for n in old}, old)
        self.assertEqual(sum(n.startswith('data/art/') for n in F), 4096 + 256)

    def test_scripts_stay_as_they_are_unless_asked(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(p.main(self.docs), 0)
        F = self.files()
        self.assertIn('window.LC_ART = 3;', F['index.html'])
        self.assertIn('/* a note */', F['app.js'])

    def test_failures_change_nothing(self):
        def art(name, change):
            self.write('data/art/' + name, change(p.text(os.path.join(self.docs, 'data', 'art', name))))
        k = p.bucket('hlr-0')[1:] + '.js'
        for what, spoil in (('cut short', lambda: art(k, lambda s: s[:-9])), ('an id twice', lambda: art(k, lambda s: s.replace('};\n', f',"hlr-0":{self.recs["hlr-0"]}}};\n'))),
                            ('an id in the wrong file', lambda: art(k, lambda s: s.replace('"hlr-0"', '"hlr-00"'))), ('no flag', lambda: self.write('index.html', '')),
                            ('a file missing', lambda: os.remove(os.path.join(self.docs, 'data', 'art', 'ff.js')))):
            with self.subTest(what):
                keep = self.files()
                spoil()
                before = self.files()
                self.assertNotEqual(before, keep)
                code, out = self.run_it(self.BROKEN)
                self.assertEqual((code, out.count('::warning::')), (1, 2), out)
                self.assertEqual(self.files(), before)
                for n, t in keep.items():
                    self.write(n, t)

    def test_one_part_failing_leaves_the_other(self):
        code, _ = self.run_it(self.BROKEN)
        F = self.files()
        self.assertEqual(code, 1)
        self.assertIn('window.LC_ART = 3;', F['index.html'])
        self.assertIn('/* a note */', F['app.js'])

    def test_the_site_asks_for_the_same_file(self):
        """the hash in app.js and in index.html's first request against bucket(); the flag as index.html writes it"""
        app = p.text(os.path.join(ROOT, 'docs', 'app.js'))
        html = p.text(os.path.join(ROOT, 'docs', 'index.html'))
        self.assertEqual(len(p.FLAG.findall(html)), 1)
        shard = re.search(r'const articleShard = [^\n]*', app).group(0)
        pre = re.search(r"let h = 0x811c9dc5;\s+for \(let i = 0; i < page\.id[^\n]*\n[^\n]*\n[^\n]* add\(lcUrl\(\(isCase [^\n]*", html).group(0)
        js = (f'const window = {{ LC_ART: 3 }}, lcUrl = x => x, add = x => x;\n{shard}\n'
              f"const pre = id => {{ const page = {{ kind: 'article', id }}; {pre}\n return own; }};\n"
              'console.log(JSON.stringify(JSON.parse(process.argv[1]).map(id => [articleShard(id, 3), pre(id), articleShard(id)])))')
        got = json.loads(subprocess.run(['node', '-e', js, json.dumps(IDS)], capture_output=True, check=True, encoding='utf-8').stdout)
        self.assertEqual(got, [[p.bucket(i), f'data/art/{p.bucket(i)}.js', p.bucket(i)[1:]] for i in IDS])


if __name__ == '__main__':
    unittest.main()
