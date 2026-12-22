"""python -m unittest tests.test_robots_ok: a barred address, or a redirect to one, is never read (local test server)."""
import http.server, os, sys, threading, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import robots_ok  # noqa: E402

SEEN = []


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        SEEN.append(self.path)
        if self.path == '/moved':
            self.send_response(302)
            self.send_header('Location', '/do/oai/')
            self.end_headers()
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'User-agent: *\nDisallow: /do/\n' if self.path == '/robots.txt' else b'page')

    def log_message(self, *a):
        pass


class Robots(unittest.TestCase):
    def test_barred(self):
        srv = http.server.HTTPServer(('127.0.0.1', 0), Site)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        at = f'http://127.0.0.1:{srv.server_port}'
        with robots_ok.open_url(at + '/article/1', 'Test/1.0', 5) as r:
            self.assertEqual(r.read(), b'page')
        for path in ('/do/oai/?verb=ListRecords', '/moved'):
            with self.assertRaises(PermissionError):
                robots_ok.open_url(at + path, 'Test/1.0', 5)
        self.assertFalse([p for p in SEEN if p.startswith('/do/')])
        srv.shutdown()
        srv.server_close()


if __name__ == '__main__':
    unittest.main()
