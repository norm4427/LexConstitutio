"""Every collection's files are there and whole (scripts/check_shards.py), and the check notices when one isn't."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import check_shards


class Shards(unittest.TestCase):
    def test_all_there(self):
        self.assertEqual(check_shards.main(), [])

    def test_notices(self):
        real = check_shards.collections
        try:
            check_shards.collections = lambda: [('x', 'x', 'case', ['00.js', 'none.js'], 2), ('y', 'y', 'case', [], None)]
            self.assertEqual(len(check_shards.main()), 2)
        finally:
            check_shards.collections = real
        with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as f:
            f.write('window.X={"a":[1,2,3],"b":"cut he')
        self.assertFalse(check_shards.whole(f.name))
        os.remove(f.name)


if __name__ == '__main__':
    unittest.main()
