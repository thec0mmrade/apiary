# Changelog

## Unreleased

- hive-tui: journal parser tolerates agent-paraphrased headers and field keys ([#6](https://github.com/thec0mmrade/apiary/pull/6))
- hive-tui: category subdirectories (`journal/`, `evidence/`) no longer become phantom foragers ([#7](https://github.com/thec0mmrade/apiary/pull/7))
- hive-tui: agent batch-format hypothesis ledgers, orchestrator claims tables, table-shaped commons files, and scored-bullet yields now parse ([#8](https://github.com/thec0mmrade/apiary/pull/8), [#9](https://github.com/thec0mmrade/apiary/pull/9))
- SKILL.md: the `events.jsonl` heartbeat is the expected default at project start, not optional ([#8](https://github.com/thec0mmrade/apiary/pull/8))

## v1.2 — 2026-12-08

- **Auto-updater rewritten in Python** (`tools/update-skill.py`, [#3](https://github.com/thec0mmrade/apiary/pull/3)): cross-platform (Linux/macOS/Windows), credential prompts suppressed, safe no-op semantics preserved — verified end-to-end in a real Windows 10 VM.
- **Updater hardened** ([#4](https://github.com/thec0mmrade/apiary/pull/4)): git resolved loudly (missing git → exit 1, no fake success); `APIARY_UPDATE_DEBUG=1` prints the reason for any no-op.
- **README rewrite** ([#5](https://github.com/thec0mmrade/apiary/pull/5)) with a hive-dashboard demo gif; inspiration credit: Lars Chittka, *The Mind of a Bee*.

## v1.1 — 2026-12-08

- Hard rule 6 widened: public/irreversible identity-bearing actions require in-the-moment confirmation.
- Weaponization: upstream-disclosure norms-check lesson (memcached won't-fix closures).
- `hive` — live/replay Textual dashboard (`tools/hive-tui/`, [#1](https://github.com/thec0mmrade/apiary/pull/1)).
- Skill auto-update tooling (`tools/update-skill.py` + agent hooks, [#2](https://github.com/thec0mmrade/apiary/pull/2)).

## v1.0 — 2026-12-06

Complete post-campaign state of the stigmergic security-research skill: the loop, the commons (5 live fields), fan-out mode, validated findings and upstream reports. See the [v1.0 release notes](https://github.com/thec0mmrade/apiary/releases/tag/v1.0).
