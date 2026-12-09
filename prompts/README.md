# Prompt library

Fill-in prompts for launching apiary sessions — research runs, maintenance, and
other recurring orchestrator work. One template per recurring task; filled
copies (instances) live in `instances/`.

## Conventions

- **Templates use `<angle-bracket>` slots.** Every template starts with a fill
  checklist; work through it before copying the prompt body.
- **The fixed sections are contract, not suggestion.** Scope rules (no hosted
  services, loopback egress), budget discipline (harness-enforced sub-caps,
  overage self-reporting), pacing (≤1 req/s), the evidence-first merge, and the
  record-format canon (`references/stigmergy.md` → *Formats the hive reads*)
  survive every fill and every fork. A target-specific need never weakens them;
  if it seems to, raise it as a design question instead.
- **Instances record provenance**: skill version tag, date, target pin, and any
  deviation from the template with its reason. Deviations are data — if an
  instance needed a change, consider whether the template should change.
- **Naming**: `prompts/<task>[-variant].md` for templates;
  `prompts/instances/<target>-<task>-<date>.md` for filled copies.
- **Watch command**: every run-launching template instructs the orchestrator
  to emit the hive-TUI watch command at launch — printed in chat *and* written
  as executable scripts in the run dir, **both platform siblings**:
  `<RUN_DIR>/watch-tui.sh` and `<RUN_DIR>/watch-tui.ps1`, so the user runs one
  path on any OS instead of copying a command out of a transcript.
- **Open the hive**: after emitting the watch scripts, every run-launching
  template instructs the orchestrator to *offer* to open the window itself
  (`hive.launch` — GUI terminal first, tmux fallback, focus handled where the
  OS allows; the `watch-tui.*` pair is its payload). The offer is always a
  question, never an action; declining is a full stop.

## Index

| Template | Use when |
|---|---|
| [`fanout-impact-hunt.md`](fanout-impact-hunt.md) | Launching a multi-session fan-out impact hunt against a new target (orchestrator session) |
| [`fanout-novelty-hunt.md`](fanout-novelty-hunt.md) | Same fan-out structure, novelty bar (`novel trigger/pattern/class` + related-work check). Variant of the impact template — keep the shared contract in sync |
| [`solo-run.md`](solo-run.md) | Running the full loop in one session (impact *or* novelty — chosen at fill time) |
| [`campaign-extension.md`](campaign-extension.md) | Extending an existing campaign with a new round — the files-only handoff pattern; findings continue the campaign numbering |
