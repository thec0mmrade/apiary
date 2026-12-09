# Changelog

## v1.6 — 2026-12-09

- **Prompt library** (`prompts/`): fill-in orchestrator prompts for recurring runs — fan-out impact hunt, fan-out novelty hunt (related-work-check bar semantics), solo run (hunt type chosen at fill time), and campaign extension (the files-only round handoff pattern); instances record skill version, date, target pin, and deviations. The run contract in each template's fixed section is test-enforced with per-template contract sets (`test_docs_conformance.py`), and SKILL.md/CLAUDE.md point at the library. Every run-launching template now instructs the orchestrator to emit the hive-TUI watch command at launch — printed in chat and written as `<RUN_DIR>/watch-tui.sh`
- **Open the hive** (`hive-tui` + `prompts/`): every run-launching template now also instructs the orchestrator to *offer* to open the watch window itself — never unasked. `tools/hive-tui/hive/launch.py` validates the run dir's `watch-tui.sh`/`watch-tui.ps1` payload first (a stale venv path is a printed error, not a window that dies), then climbs GUI-first: the terminal you're in with focus restored where an API exists (the compositor's window-management IPC, kitty `--keep-focus`, X11/xdotool, `wt`+`SetForegroundWindow`), tmux `new-window -d` second, the printed manual command last. Exit codes 0/1/2; the orchestrator relays the launcher's output verbatim and logs the offer + decision as one journal line. Verified live on a Wayland compositor with window-management IPC (focus restore asserted), live again with it suppressed (generic Wayland), and on Windows 10 in the test VM (offline-staged embeddable python + wheels; both the no-`wt` minimized fallback and the `wt` portable-tab branch with the dashboard confirmed rendering; the `SetForegroundWindow` restore is refused by the foreground-lock and the message says so) — the macOS branches are unit-tested only

## v1.5 — 2026-12-08

The steering turn: format tolerance taught instead of just implemented, plus a deposit-parser fix found live.

- **Docs — the agent-format canon** ([#15](https://github.com/thec0mmrade/apiary/pull/15)): `references/stigmergy.md` now teaches the shapes the hive's parsers accept (typed record ids, finding heading variants with bar-in-heading, yields scoring vocabulary incl. qualifiers, claims column renames, deposit section-title paraphrases); `templates/finding.md`/`hypothesis.md` document their agent heading forms; `templates/forager-brief.md` carries the canon to foragers (plus the paraphrase allowance); `templates/events.md` forbids field aliases; SKILL.md points at the canon; `CLAUDE.md` and the hive-tui README's tolerance notes brought up to date. A docs↔parser conformance test parses the templates' own example blocks, so doc rot breaks the build
- **Deposits**: section-title paraphrases (`Proposed KB rows (known-behaviors.md)`, `Lead status updates`) no longer drop trace kinds — round D's F-3 file lost 15 of 18 traces ([#14](https://github.com/thec0mmrade/apiary/pull/14))
- hive-tui: hardened the live-append test's debounce ceiling (4 s → 15 s, break-early) — it flaked under heavy machine load

## v1.4 — 2026-12-08

Display-accuracy sweep: a systematic audit that folded the live round-D run through the app's own pipeline and cross-checked every displayed value against ground truth found ten defects — all fixed ([#13](https://github.com/thec0mmrade/apiary/pull/13)):

- **Findings**: section headings (`Duplicate-observation reinforcement`, `Below-bar / boundary notes`, hypothesis closures) no longer become finding records; ids are typed (`FIND-*` live convention, `F-NNNN` template). Bars parse from headings too, and a `REFUTED (protective)` finding no longer displays impact-proven.
- **Hypotheses**: batch section headings (`## F-1 (federated enumeration…)`) no longer become hypotheses; verbose agent statuses (`PASS (D0-…, 200)`, `CLOSED below-bar (masked)`, `BAR-CROSSER I5`) fold onto the canonical vocabulary — status counts, filters, and canvas proven-heat read correctly.
- **Commons**: `VERY HIGH` / `LOW-MED` yield bullets parse (the round's highest-yield seam was invisible — the `minio · 0✶` node now shows real crossings); non-builtin targets group deposits correctly.
- **Store**: anomaly fingerprints fall back to the heartbeat's `note`; note-shaped deposit events render instead of blank rows; finding re-reports with empty fields no longer clobber known values; the budget envelope sums claimed sub-caps instead of double-counting the orchestrator's round total (live: `184/115` → `107/120`, matching the orchestrator's own ledger).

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
