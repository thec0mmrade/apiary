#!/usr/bin/env bash
# Fast-forward this apiary skill clone from origin.
#
# Safe to call at any frequency (agent hooks, timers, by hand): no-op when
# up to date, offline, or diverged — never force-updates local work.
#
# Resolves the repo root from this script's own location, so it works from
# any clone. Override with APIARY_SKILL_REPO to target another checkout.

set -euo pipefail

REPO="${APIARY_SKILL_REPO:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
export GIT_TERMINAL_PROMPT=0

cd "$REPO"
git fetch origin main --quiet || exit 0          # offline / unreachable: keep current
if git merge-base --is-ancestor HEAD origin/main; then
    git pull --ff-only --quiet origin main       # behind or equal: fast-forward
fi
# diverged (local commits): leave untouched — update manually
