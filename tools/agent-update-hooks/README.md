# Keeping an installed apiary skill up to date

The skill is consumed by copying or symlinking a clone of this repo into an
agent's skill directory. A clone does not track `origin` by itself, so
installs go stale until something updates them. `tools/update-skill.sh` is a
safe, idempotent updater: it fast-forwards its own clone from `origin/main`
and is a no-op when already up to date, offline, or diverged (it never
force-updates local work).

Run it from any clone, by hand or on a schedule:

```sh
tools/update-skill.sh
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
            "command": "timeout 10 <path-to-clone>/tools/update-skill.sh",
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

**Any agent / belt-and-braces** — a cron or systemd user timer running
`<path-to-clone>/tools/update-skill.sh` hourly keeps every checkout fresh
regardless of hook support.
