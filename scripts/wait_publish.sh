#!/bin/sh
# Waits until GitHub Pages is not in the middle of publishing. Run it right before merging or pushing to main: GitHub's own
# Pages build is cancelled by the next push, so pushes that come faster than a build (3 to 5 minutes) leave the site unpublished.
# Usage: sh scripts/wait_publish.sh [seconds to wait at most, default 540]. Always exits 0; prints how it ended.
# Needs gh signed in (or GH_TOKEN with actions: read in a workflow).
R=${GITHUB_REPOSITORY:-norm4427/LexConstitutio}
END=$(( $(date +%s) + ${1:-540} ))
SINCE=$(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || date -u -v-1H +%Y-%m-%dT%H:%M:%SZ)   # two old runs are stuck as "queued" for good
while :; do
  N=$(gh api "repos/$R/actions/runs?branch=main&per_page=100&created=%3E%3D$SINCE" --jq '[.workflow_runs[] | select((.name == "pages build and deployment" or .name == "Publish the site") and .status != "completed")] | length' 2>/dev/null)
  [ "${N:-0}" = 0 ] && { echo "no publish is running"; exit 0; }
  [ "$(date +%s)" -ge "$END" ] && { echo "a publish is still running after the wait"; exit 0; }
  sleep 20
done
