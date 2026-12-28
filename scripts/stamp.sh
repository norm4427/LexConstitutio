#!/bin/sh
# Stamps a fresh version on every stylesheet/script URL in docs/index.html (and on data files loaded by app.js),
# so browsers fetch the new files right after a deploy instead of using GitHub Pages' 10-minute cache.
# Run from the repo root before committing:  sh scripts/stamp.sh
# Refresh the "Data as of" dates first (docs/data/asof.js), with whichever Python is installed.
# and the per-article files (scripts/build_article_shards.py), so article pages follow every change to articles.js,
# and the small lists the Articles, author, Most influential and Cases pages open with (scripts/build_browse.py),
# and the records that Guide, statute, book, outline and clause pages name (scripts/build_page_picks.py),
# and the Articles word search (scripts/build_article_search.py),
# and the home page's list of coming arguments (scripts/build_home_court.py) and "On this day" lists (scripts/build_on_day.py).
# "sh scripts/stamp.sh code" skips those rebuilds (two minutes): for a change to scripts and stylesheets only.
# A step that fails is named at the end and the exit code is 1; the page versions are still stamped.
FAILED=
PY=
for p in python3 python py; do if $p -c 'import sys' >/dev/null 2>&1; then PY=$p; break; fi; done
[ -n "$PY" ] || { echo "stamp.sh: no Python found" >&2; exit 1; }
[ "$1" = code ] || for s in build_asof build_home_court build_article_shards build_browse build_page_picks build_circuit_sc build_article_search build_coverage build_case_extras build_article_shortrefs build_on_day; do
  $PY scripts/$s.py || FAILED="$FAILED $s.py"
done
[ "$1" = code ] || $PY scripts/check_shards.py --write || FAILED="$FAILED check_shards.py"
# the first view's script, copied from parts of app.js
$PY scripts/build_first.py || FAILED="$FAILED build_first.py"
V=$(date +%Y%m%d%H%M)
sed -i -E "s#(href|src)=\"([^\"?]+\.(css|js))(\?v=[0-9a-z]+)?\"#\1=\"\2?v=$V\"#g; s#window\.LC_VER='[^']*'#window.LC_VER='$V'#" docs/index.html
grep -q "window.LC_VER" docs/index.html || sed -i "s#<script src=\"data/articles.js#<script>window.LC_VER='$V'</script>\n  &#" docs/index.html
# then each file its own version, so an unchanged file keeps its address (scripts/file_versions.py)
$PY scripts/file_versions.py || FAILED="$FAILED file_versions.py"
echo "stamped v=$V"
[ -z "$FAILED" ] || { echo "stamp.sh: FAILED:$FAILED" >&2; exit 1; }
