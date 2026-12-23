"""Robots rules for the harvest scripts: nothing is read from an address its site's robots.txt bars, redirects included.

In Python:  import robots_ok
            robots_ok.allowed(url, ua)          # raises PermissionError when barred
            robots_ok.open_url(url, ua, 120)    # the same check, then urlopen, following only redirects that are allowed
In a shell: python scripts/robots_ok.py <url> <user agent>      # exit code 0 = allowed, 1 = barred or not known

robots.txt refused (401, 403, 429) or failing (5xx) counts as barred; a missing one (other 4xx) allows everything.
As of Dec 22, 2026 every Digital Commons repository checked (over 200 feeds in our lists) bars /do/, which holds its OAI record feed
(/do/oai/), so harvest.sh, harvest_recent.sh, journal_harvest.py, repo_copies.py and archive_copies.py skip those journals.
"""
import functools, sys, urllib.error, urllib.request, urllib.robotparser


@functools.lru_cache(None)
def robots(site, ua):
    rp = urllib.robotparser.RobotFileParser()
    try:
        with urllib.request.urlopen(urllib.request.Request(site + '/robots.txt', headers={'User-Agent': ua}), timeout=30) as r:
            rp.parse(r.read().decode('utf-8', 'replace').splitlines())
    except urllib.error.HTTPError as e:
        rp.disallow_all, rp.allow_all = e.code in (401, 403, 429) or e.code >= 500, 404 <= e.code < 500 and e.code != 429
    return rp


def allowed(url, ua):
    if not robots('/'.join(url.split('/')[:3]), ua).can_fetch(ua, url):
        raise PermissionError('robots.txt bars ' + url)


class Redirects(urllib.request.HTTPRedirectHandler):       # a DOI or an old address can lead to a site that bars scripts
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        allowed(newurl, req.get_header('User-agent'))
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(Redirects)


def open_url(url, ua, timeout, data=None):
    allowed(url, ua)
    return OPENER.open(urllib.request.Request(url, headers={'User-Agent': ua}, data=data), timeout=timeout)


if __name__ == '__main__':
    try:
        allowed(sys.argv[1], sys.argv[2])
    except Exception as e:
        sys.exit(f'skipped: {e}')
