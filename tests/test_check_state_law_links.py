"""python -m unittest tests.test_check_state_law_links: what counts as a working official link (local test server)."""
import http.server
import os
import sys
import threading
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import check_state_law_links as K  # noqa: E402

PAGES = {'/law.pdf': (200, 'application/pdf', b'%PDF-1.7 ...'), '/act/19': (200, 'text/html', b'<h1>2023 Wisconsin Act 19</h1>'),
         '/act/20': (200, 'text/html', b'<p>Page not found</p>'), '/act/21': (200, 'text/html', b'<p>Session laws</p>'),
         '/locked': (403, 'text/html', b'no'), '/robots.txt': (404, 'text/plain', b'')}


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        code, ctype, body = PAGES.get(self.path, (404, 'text/html', b'missing'))
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class Check(unittest.TestCase):
    def test_verdicts(self):
        srv = http.server.HTTPServer(('127.0.0.1', 0), Site)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        at = f'http://127.0.0.1:{srv.server_port}'
        K.time.sleep = lambda s: None
        self.assertEqual(K.check(at + '/law.pdf', '2023-c5')[0], 'pass')
        self.assertEqual(K.check(at + '/act/19', '2023-a19')[0], 'pass')
        self.assertEqual(K.check(at + '/act/20', '2023-a20')[0], 'fail')
        self.assertEqual(K.check(at + '/act/21', '2023-a21')[0], 'fail')     # a page that is not the law
        self.assertEqual(K.check(at + '/nothing', '2023-a22')[0], 'fail')
        self.assertEqual(K.check(at + '/locked', '2023-a23')[0], 'stop')
        srv.shutdown()
        srv.server_close()

    def test_sample(self):
        rows = [[f'{y}-a1', '', y, 1] for y in range(1995, 2025)]
        s = K.sample(rows, 4)
        self.assertEqual([r[2] for r in s], [1995, 2005, 2014, 2024])
        self.assertEqual(K.number('ga135-hb33'), '33')
        self.assertEqual(K.number('pa-97-1108'), '1108')


if __name__ == '__main__':
    unittest.main()
