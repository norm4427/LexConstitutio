#!/bin/sh
# Run it right before merging or pushing to main. Since Dec 22, 2026 the site is published by .github/workflows/publish.yml, which a
# later push cannot cancel, so this returns at once. It waits only while GitHub's own Pages build ("pages build and deployment",
# used when Settings > Pages > Source is a branch) is running, because a push does cancel that one.
# Usage: sh scripts/wait_publish.sh [seconds to wait at most, default 540]. Always exits 0; prints how it ended.
# Needs gh signed in (or GH_TOKEN with actions: read in a workflow).
R=${GITHUB_REPOSITORY:-norm4427/LexConstitutio}
END=$(( $(date +%s) + ${1:-540} ))
SINCE=$(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || date -u -v-1H +%Y-%m-%dT%H:%M:%SZ)   # two old runs are stuck as "queued" for good
while :; do
  N=$(gh api "repos/$R/actions/runs?branch=main&per_page=100&created=%3E%3D$SINCE" --jq '[.workflow_runs[] | select(.name == "pages build and deployment" and .status != "completed")] | length' 2>/dev/null)
  [ "${N:-0}" = 0 ] && { echo "nothing to wait for"; exit 0; }
  [ "$(date +%s)" -ge "$END" ] && { echo "a publish is still running after the wait"; exit 0; }
  sleep 20
done
