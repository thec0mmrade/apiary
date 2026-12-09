# hive: a live terminal dashboard for apiary runs

`hive` watches an apiary run directory and shows the loop as it happens: which phase each forager is in, the hypotheses and their statuses, probe pacing, findings by impact class, and the commons the run is reading and writing. It also replays finished runs, with pause, scrub and speed controls.

Built with [Textual](https://textual.textualize.io/) and [watchfiles](https://watchfiles.helpmanual.io/) for live updates. This tool isn't part of the skill's agent-facing path.

## Install

```sh
cd tools/hive-tui
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"     # Windows
# .venv/bin/python -m pip install -e ".[dev]"       # macOS / Linux
```

## Run

```sh
python -m hive --demo                         # replay a bundled, synthetic 3-forager campaign (x4 speed)
python -m hive path/to/run-dir                # watch a run live
python -m hive path/to/run-dir --replay       # replay a finished run
python -m hive path/to/run-dir --target memcached   # also pull commons/memcached/claims.md leases + deposits in as foragers
textual serve "python -m hive --demo"         # the same UI in a browser tab (needs: pip install textual-dev)
```

`--commons` points at a commons directory and defaults to this repo's `commons/`. The `--speed N` option sets the replay multiplier.

## Opening the watch window

The prompt library's run templates (see `prompts/` → *Open the hive*) have the orchestrator **offer** to open the dashboard for the user, then launch it through:

```sh
.venv/bin/python -m hive.launch path/to/run-dir          # macOS / Linux
.venv\Scripts\python.exe -m hive.launch path\to\run-dir  # Windows
```

The launcher never re-derives TUI arguments: the payload is the run dir's own `watch-tui.sh` / `watch-tui.ps1` (the watch-command section's output), validated first — a stale venv path is a printed error (exit 2), never a window that opens and dies. Ladder, GUI first:

- **GUI terminal** — the terminal this process is sitting in, else the first installed (`gnome-terminal`, `konsole`, `xfce4-terminal`, `kitty`, `wezterm`, `alacritty`, `xterm`); macOS picks iTerm2/Terminal.app; Windows prefers `wt`. Focus is restored where an API exists: the compositor's window-management IPC, kitty remote control (`--keep-focus`), X11 via xdotool, Windows via `GetForegroundWindow`/`SetForegroundWindow`. Plain Wayland has no such API — the launcher says plainly that focus moves. iTerm2 keeps your tab selected; Terminal.app re-activates the previously frontmost app.
- **tmux** — `new-window -d` inside a session (never takes focus); a detached `hive-<target>` session when not in one, with the attach command printed.
- **Manual** — the exact command, printed (exit 1).

Exit codes: `0` opened (or tmux session started) · `1` not possible, manual command printed · `2` payload problem (missing or stale). `--terminal NAME` forces a specific terminal; `--dry-run` prints the decision without launching.

Verification status: **a Wayland compositor with a window-management IPC** — live (focus restore asserted), and live again with that IPC suppressed, which is the **generic-Wayland** branch (focus observed moving to the new window and staying — its documented behavior). **Windows 10** live in the `apiary-wintest` VM — offline staged python + wheels, both the no-`wt` minimized fallback and the `wt` portable-tab branch exercised (tab opens, dashboard confirmed rendering). Windows focus restore is best-effort by OS design: `SetForegroundWindow` from a background process is refused (foreground-lock), the launcher admits it in its message. **macOS** branches are implemented from the documented behavior of other tools and unit-tested with injected seams — no such hardware in this repo's loop.


## What it reads

A run directory holds the working files from `templates/`. `hive` finds them by name, up to three levels deep:

| File | Used for |
|---|---|
| `journal*.md` | objective, hunt type, `**Phase**:` line, open anomalies |
| `hypothes*s*.md` / `ledger*.md` | `## H-… [status: …]` blocks and the batch-ledger table |
| `evidence*.md` | entry **headers only** (`### E-… (H-… / target: … / ts)`), plus FLAG and `type: anomaly` markers. Request and response blocks are never read into the UI. |
| `findings*.md` | `## F-… [status: …]` records, impact bar, attack class |
| `events*.jsonl` | the structured stream, expected by default at project start (SKILL.md); see [`templates/events.md`](../../templates/events.md) |

The parsers are tolerant of agent drift, because agents don't copy templates verbatim: paraphrased journal headers (`# Research Journal — …`, `**Objective (impact hunt)**:`), project-prefixed hypothesis ids with title-carried statuses (`## HP-1 · HIGH · <family>`, PARKED/CLOSED/ANOMALY), plain `- Observable:` lines, orchestrator claims tables (`forager` / `budget sub-cap` columns), table-shaped commons files (avoid/leads as id/seed/status tables), and scored-bullet yields (`- <family>: HIGH (2 findings)` — `VERY HIGH`/`LOW-MED` qualifiers included). Since v1.4: finding ids in either convention (`F-NNNN` template, `FIND-*` live) with the bar stated in the heading (`## FIND-4 · I5 · …`), title-word statuses (`REFUTED` → refuted), verbose agent statuses folded onto the canonical vocabulary (`PASS (D0-…, 200)` → confirmed, `CLOSED below-bar (…)` → parked), note-shaped deposit/anomaly events (`dest`/`note` fields), and paraphrased deposit section titles (`## Proposed KB rows (known-behaviors.md)`). The taught form of all of this lives in `references/stigmergy.md` → *Formats the hive reads*; `test/test_docs_conformance.py` keeps the docs and the parsers in lock-step.

The `events.jsonl` heartbeat is the most reliable source — it is schema'd, so prose-format drift doesn't touch it. The markdown files remain the record of truth; where the two disagree, markdown wins.

Fan-out runs keep one subdirectory per forager (`foragers/F1/journal.md` …); the subdirectory attributes the file **only when its name is a forager id** (`F1`, `f-2` → `F-1`/`F-2`) — category subdirectories (`journal/`, `evidence/`) leave events un-attributed. Fenced code blocks are skipped, so template examples are never mistaken for data.

The reducer is idempotent per ID, so the same fact can arrive from both markdown and JSONL and still count once. Live markdown edits re-parse only the changed file.

## Views and keys

| Key | View |
|---|---|
| `1` | **Hive**: phase chips (who's where), the animated honeycomb, the research-journal log, and run stats |
| `2` | **Foragers**: leases, status, phase, budget burn, req/s with a pacing warning above 1 req/s, and an activity sparkline |
| `3` | **Hypotheses**: a filterable ledger with a detail pane (fragment, observable, evidence, status history) |
| `4` | **Findings**: the impact-class grid (I1–I5, novelty) and each finding's discovery chain |
| `5` | **Commons**: a per-target tree of marks, aversion marks, landmarks (stale ones marked) and leases, plus a yield-gradient chart |

`space` pauses replay, or holds incoming events when live. `+` and `-` change speed, `[` and `]` scrub 25 events, `home` and `end` jump to the start or end. `f` cycles the hypothesis status filter, `/` searches, `r` reloads the commons, `ctrl+p` opens the command palette, and `q` quits. Mouse works everywhere.

`<` and `>` narrow or widen the research journal, and the divider between the hive and the journal is draggable. The hypotheses view's detail pane has a draggable divider too. Both panes re-wrap their content to whatever width they are given.

### The hive canvas

Each hypothesis family (a seam of the corpus) is a honeycomb cell. Its border heats toward amber as probes land in it, then decays, which makes the yield gradient visible. Each forager is a bee that works its current family and flies to the `◈ commons` cell during cascade. Probes throw sparks (`✦` marks a flagged probe), an anomaly shows as `?`, and a finding sets off a ring burst.

## Tests

```sh
.venv/Scripts/python -m pytest
```

The tests parse the real `commons/` files and the `templates/`, fold the demo campaign, exercise the JSONL tailer and replay clock, and drive the app headlessly with Textual's pilot, including a live append. They live in `test/` because the root `.gitignore` excludes `tests/`.
