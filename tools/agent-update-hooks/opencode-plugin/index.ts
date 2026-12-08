/**
 * apiary skill auto-update: fast-forward the installed skill clone before
 * prompts resolve skills. Throttled to one check per 10 minutes; silent
 * no-op when offline, up to date, or diverged.
 *
 * Install (pick one):
 *   1. Point the global `plugins` array in opencode.json at this directory
 *      (the clone's own copy — it then updates with the skill repo itself):
 *         "plugins": ["<path-to-clone>/tools/agent-update-hooks/opencode-plugin"]
 *      and run `npm install` once in this directory so `@opencode/plugin` resolves.
 *   2. Or copy this file to ~/.config/opencode/plugins/apiary-update/ — resolution
 *      then walks up to ~/.config/opencode/node_modules (`npm install @opencode/plugin`).
 */
import { spawnSync } from "node:child_process"
import { existsSync } from "node:fs"
import { fileURLToPath } from "node:url"
import { dirname, join, resolve } from "node:path"
import { homedir } from "node:os"
import { Plugin } from "@opencode/plugin"

const MIN_INTERVAL_MS = 10 * 60 * 1000
const FALLBACK_REPO = join(homedir(), "Documents", "claude", "Apiary", "apiary")

let lastCheck = 0

/** Repo root, derived from this file's location when it lives inside the clone. */
function skillRepo(): string {
  const here = dirname(fileURLToPath(import.meta.url)) // …/tools/agent-update-hooks/opencode-plugin
  const repo = resolve(here, "../../..")               // → clone root
  if (existsSync(join(repo, "SKILL.md"))) return repo
  return process.env.APIARY_SKILL_REPO ?? FALLBACK_REPO
}

export default Plugin.define({
  id: "apiary-skill-update",
  setup(ctx) {
    ctx.session.hook("prompt", () => {
      const now = Date.now()
      if (now - lastCheck < MIN_INTERVAL_MS) return
      lastCheck = now
      try {
        // Blocking on purpose: the pull must land before skill resolution.
        // update-skill.sh is a no-op when up to date, offline, or diverged.
        spawnSync("timeout", ["10", join(skillRepo(), "tools", "update-skill.sh")],
                 { stdio: "ignore" })
      } catch {
        // never block a prompt on an update check
      }
    })
  },
})
