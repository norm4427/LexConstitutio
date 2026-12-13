"""Shared polite fetcher for the fetch_<state>_code.py scripts (1 request/second or the robots crawl-delay,
resumable cache, timeouts retried, 404 marker, 401/403/429 stops the job)."""
import os, sys, time, urllib.request, urllib.error

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
UA = 'LexConstitutio-research/1.0 (non-commercial legal-text index; 1 request/second)'


class Fetcher:
    def __init__(self, delay=1.05):
        self.delay = delay
        self.last = 0.0

    def get(self, url, path, force=False):
        """Download url to path (cached). Returns bytes, or None for a real 404."""
        if not force and os.path.exists(path) and os.path.getsize(path) > 0:
            return open(path, 'rb').read()
        if os.path.exists(path + '.404'):
            return None
        os.makedirs(os.path.dirname(path), exist_ok=True)
        for attempt in range(8):
            wait = self.delay - (time.time() - self.last)
            if wait > 0:
                time.sleep(wait)
            self.last = time.time()
            try:
                req = urllib.request.Request(url, headers={'User-Agent': UA})
                with urllib.request.urlopen(req, timeout=90) as r:
                    data = r.read()
                self.last = time.time()
                with open(path + '.part', 'wb') as f:
                    f.write(data)
                os.replace(path + '.part', path)
                return data
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    open(path + '.404', 'w').write(url)
                    return None
                if e.code in (403, 401, 429):
                    sys.exit('STOP: HTTP %d from %s' % (e.code, url))
                print('  HTTP %d, retry %d: %s' % (e.code, attempt + 1, url), flush=True)
                time.sleep(5 * (attempt + 1))
            except Exception as e:  # timeout, connection reset
                print('  retry %d: %s' % (attempt + 1, e), flush=True)
                time.sleep(5 * (attempt + 1))
        sys.exit('giving up on ' + url)
