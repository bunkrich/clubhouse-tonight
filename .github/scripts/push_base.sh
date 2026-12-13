#!/usr/bin/env bash
# Prints the commit to compare HEAD with to see everything this push changed (used by heartbeat.yml).
#
# One push can carry several commits. Comparing HEAD with HEAD~1 only sees the last one, so a log row pushed underneath
# another commit looked "unchanged" and sent no ping. GitHub says where the branch was before the push
# (github.event.before); this fetches that one commit, because the checkout is shallow.
# If it isn't there (a new branch sends all zeros, a forced push can drop it), fall back to HEAD~1, the old comparison.
#
# Usage: base=$(bash .github/scripts/push_base.sh "${{ github.event.before }}")      Always exits 0 and prints one value.
before="${1:-}"
if [[ "$before" =~ ^[0-9a-f]{40}$ && ! "$before" =~ ^0+$ ]]; then
  git cat-file -e "$before^{commit}" 2>/dev/null || git fetch --quiet --no-tags --depth=1 origin "$before" >/dev/null 2>&1
  if git cat-file -e "$before^{commit}" 2>/dev/null; then echo "$before"; exit 0; fi
fi
echo "::warning::the commit before this push isn't available; checking the last commit only" >&2
echo "HEAD~1"
