#!/bin/sh
# Stamps a fresh version on every stylesheet/script URL in docs/index.html (and on data files loaded by app.js),
# so browsers fetch the new files right after a deploy instead of using GitHub Pages' 10-minute cache.
# Run from the repo root before committing:  sh scripts/stamp.sh
# Refresh the "Data as of" dates first (docs/data/asof.js), with whichever Python is installed.
# and the per-article files (scripts/build_article_shards.py), so article pages follow every change to articles.js,
# and the small lists the Articles, author, Most influential and Cases pages open with (scripts/build_browse.py),
# and the Articles word search (scripts/build_article_search.py).
# "sh scripts/stamp.sh code" skips those rebuilds (two minutes): for a change to scripts and stylesheets only.
[ "$1" = code ] || for p in python3 python py; do if $p -c 'import sys' >/dev/null 2>&1; then $p scripts/build_asof.py; $p scripts/build_article_shards.py; $p scripts/build_browse.py; $p scripts/build_article_search.py; $p scripts/build_coverage.py; $p scripts/build_case_extras.py; $p scripts/build_article_shortrefs.py; break; fi; done
V=$(date +%Y%m%d%H%M)
sed -i -E "s#(href|src)=\"([^\"?]+\.(css|js))(\?v=[0-9a-z]+)?\"#\1=\"\2?v=$V\"#g; s#window\.LC_VER='[^']*'#window.LC_VER='$V'#" docs/index.html
grep -q "window.LC_VER" docs/index.html || sed -i "s#<script src=\"data/articles.js#<script>window.LC_VER='$V'</script>\n  &#" docs/index.html
# then each file its own version, so an unchanged file keeps its address (scripts/file_versions.py)
for p in python3 python py; do if $p -c 'import sys' >/dev/null 2>&1; then $p scripts/file_versions.py; break; fi; done
echo "stamped v=$V"
