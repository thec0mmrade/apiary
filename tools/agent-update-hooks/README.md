# Keeping an installed apiary skill up to date

The skill is consumed by copying or symlinking a clone of this repo into an
agent's skill directory. A clone does not track `origin` by itself, so
installs go stale until something updates them. `tools/update-skill.py` is a
safe, idempotent updater (pure Python — Linux, macOS, and Windows): it
fast-forwards its own clone from `origin/main` and is a no-op when already up
to date, offline, or diverged (it never force-updates local work). Requires
`git` on PATH; suppresses credential prompts so it can never hang a hook.

Run it from any clone, by hand or on a schedule:

```sh
python tools/update-skill.py
```

## Agent hooks (check before each run)

**Claude Code** — a `SessionStart` hook in `~/.claude/settings.json`:

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume",
        "hooks": [
          { "type": "command",
            "command": "python <path-to-clone>/tools/update-skill.py",
            "timeout": 15 }
        ]
      }
    ]
  }
}
```

**OpenCode** — a server plugin whose `prompt` hook runs during prompt
admission, *before* skill resolution (throttled to one check per 10 minutes):

1. Make `@opencode/plugin` resolvable next to the plugin: `npm install` in
   `tools/agent-update-hooks/opencode-plugin/`, or copy the file to
   `~/.config/opencode/plugins/apiary-update/` and `npm install @opencode/plugin`
   in `~/.config/opencode/`.
2. Point the global `plugins` array in `opencode.json(c)` at the directory:
   `"plugins": ["<path-to-clone>/tools/agent-update-hooks/opencode-plugin"]`.
   When it points at the clone's own copy, the hook updates with the repo.

**Any agent / belt-and-braces** — a cron, systemd user timer, or Windows
Task Scheduler job running `python <path-to-clone>/tools/update-skill.py`
hourly keeps every checkout fresh regardless of hook support.

## Windows verification

The updater was exercised on a real Windows 10 environment (Windows Python
3.12 embeddable + Git for Windows 2.56, in a KVM-accelerated VM): a clone
pinned behind `origin/main` fast-forwarded, a second run was a no-op, and a
diverged clone (local commits) was left untouched. Requirements: `git` and
`python` on `PATH`. Set `APIARY_UPDATE_DEBUG=1` to print the reason for any
no-op (offline, diverged, etc.) to stderr.
