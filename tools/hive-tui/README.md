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

## What it reads

A run directory holds the working files from `templates/`. `hive` finds them by name, up to three levels deep:

| File | Used for |
|---|---|
| `journal*.md` | objective, hunt type, `**Phase**:` line, open anomalies |
| `hypothes*s*.md` / `ledger*.md` | `## H-… [status: …]` blocks and the batch-ledger table |
| `evidence*.md` | entry **headers only** (`### E-… (H-… / target: … / ts)`), plus FLAG and `type: anomaly` markers. Request and response blocks are never read into the UI. |
| `findings*.md` | `## F-… [status: …]` records, impact bar, attack class |
| `events*.jsonl` | the optional structured stream, see [`templates/events.md`](../../templates/events.md) |

Fan-out runs can keep one subdirectory per forager (`foragers/F1/journal.md` …). The subdirectory name becomes the forager ID. Fenced code blocks are skipped, so template examples are never mistaken for data.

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
