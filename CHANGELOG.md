# Changelog

## v1.3 — 2026-12-08

Dashboard hardening driven by the live MinIO campaign — five PRs, all triggered by format drift a real multi-session hunt exposed:

- **Journal parser tolerates agent-paraphrased headers** (`# Research Journal — …`, `**Objective (impact hunt)**:`) ([#6](https://github.com/thec0mmrade/apiary/pull/6))
- **Category subdirectories** (`journal/`, `evidence/`) no longer become phantom foragers — attribution requires a forager id ([#7](https://github.com/thec0mmrade/apiary/pull/7))
- **Agent batch-format hypothesis ledgers** (`## HP-1 · HIGH · <family>`, PARKED/CLOSED/ANOMALY title words) parse ([#8](https://github.com/thec0mmrade/apiary/pull/8)); **SKILL.md**: the `events.jsonl` heartbeat is the expected default at project start
- **Commons parsers for agent table formats**: orchestrator claims tables (`forager` / `budget sub-cap`), table-shaped avoid/leads, scored-bullet yields ([#9](https://github.com/thec0mmrade/apiary/pull/9))
- **Journal repair is state-driven** ([#11](https://github.com/thec0mmrade/apiary/pull/11)): writes rendered at zero width flag the log dirty; show/resize consume the flag (same-width resizes included); zero-width rewraps retry instead of dropping — no more one-character strips surviving a busy session
- **Docs**: parser-tolerance semantics in the hive-tui README; CHANGELOG restructured ([#10](https://github.com/thec0mmrade/apiary/pull/10))

The loop and the commons are unchanged; see the [v1.0](https://github.com/thec0mmrade/apiary/releases/tag/v1.0)–[v1.2](https://github.com/thec0mmrade/apiary/releases/tag/v1.2) notes for the full tour.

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
