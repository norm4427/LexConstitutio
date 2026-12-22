#!/bin/sh
# Runs every test in tests/ (Python 3.12 and Node 22; pip install -r requirements.txt first; page-size.cjs also needs Playwright's Chromium), a few at a time.
# Usage, from the repository root: sh scripts/run_tests.sh [how many at once, default 4]. Prints the failures; exit code 1 if any.
PY=$(command -v python3.12 || command -v python3 || command -v python)
export PY PYTHONIOENCODING=utf-8
OUT=$(mktemp -d); export OUT
ls tests/test_*.py tests/*.cjs tests/*.mjs | xargs -P "${1:-4}" -I{} sh -c '
  T=$(date +%s); f={}; n=$(basename "$f"); m=${n%.py}
  case $f in
    *.py) if grep -q "^import unittest\|^from unittest\|import.*unittest" "$f"; then "$PY" -m unittest "tests.$m"; else "$PY" "$f"; fi ;;
    *) node "$f" ;;
  esac > "$OUT/$n.log" 2>&1 && echo "ok   $n ($(( $(date +%s) - T ))s)" || { echo "FAIL $n"; tail -25 "$OUT/$n.log" | cut -c1-400; echo "$n" >> "$OUT/failed"; }'
if [ -s "$OUT/failed" ]; then echo "$(wc -l < "$OUT/failed") failed:" $(cat "$OUT/failed"); exit 1; fi
echo "all passed"
