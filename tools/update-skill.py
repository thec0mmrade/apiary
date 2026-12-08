#!/usr/bin/env python3
"""Fast-forward this apiary skill clone from origin.

Safe to call at any frequency (agent hooks, timers, by hand): no-op when up
to date, offline, or diverged — never force-updates local work. Pure Python
so the same file works on Linux, macOS, and Windows (no shell, no coreutils).

Resolves the repo root from this script's own location, so it works from any
clone. Override with APIARY_SKILL_REPO to target another checkout.

Set APIARY_UPDATE_DEBUG=1 to print the reason for every no-op to stderr.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(os.environ.get("APIARY_SKILL_REPO") or Path(__file__).resolve().parent.parent)
DEBUG = os.environ.get("APIARY_UPDATE_DEBUG") == "1"


def debug(message: str) -> None:
    if DEBUG:
        print(f"update-skill: {message}", file=sys.stderr)


def main() -> int:
    git_exe = shutil.which("git")
    if not git_exe:
        print("update-skill: git not found on PATH — cannot update", file=sys.stderr)
        return 1

    def git(*args: str, timeout: float = 30) -> subprocess.CompletedProcess:
        # Suppress any credential prompts: an interactive ask would hang a hook.
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "echo"}
        return subprocess.run([git_exe, *args], cwd=REPO, env=env,
                              capture_output=True, text=True, timeout=timeout)

    try:
        fetch = git("fetch", "origin", "main")
        if fetch.returncode != 0:
            debug(f"fetch failed (offline?): rc={fetch.returncode} {fetch.stderr.strip()}")
            return 0  # offline / unreachable: keep current
        head = git("rev-parse", "HEAD").stdout.strip()
        origin = git("rev-parse", "origin/main").stdout.strip()
        if not head or not origin:
            debug("could not resolve HEAD or origin/main")
            return 0
        if git("merge-base", "--is-ancestor", head, origin).returncode != 0:
            debug("clone diverged from origin/main — leaving untouched")
            return 0  # diverged (local commits): leave untouched — update manually
        result = git("merge", "--ff-only", "origin/main", timeout=60)
        return result.returncode  # 0, or a real failure worth surfacing
    except (subprocess.TimeoutExpired, OSError) as exc:
        debug(f"unexpected failure: {exc}")
        return 0  # git missing, network stall, etc.: keep current


if __name__ == "__main__":
    sys.exit(main())
