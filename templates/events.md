# Event stream (`events.jsonl`, optional)

A machine-readable heartbeat for a run, written alongside the journal so a dashboard (`tools/hive-tui/`) can follow the run live and replay it afterward. **Optional**: the markdown working files stay the record of truth; the stream only mirrors state changes that are already being written there.

One JSON object per line, append-only, in the run directory. Single session: `events.jsonl`. Fan-out: each forager writes `events-<forager-id>.jsonl` (e.g. `events-F-1.jsonl`) in its own run directory, next to its journal.

```json
{"ts": "2026-12-07T14:22:05Z", "run": "<run-id>", "forager": "F-1", "type": "hyp.status", "id": "H-0007-003", "status": "flagged"}
```

- `ts`: ISO-8601 UTC **from the harness clock**, never recalled (same rule as commons dates).
- `forager`: the forager ID, or `null` for a single-session run / the orchestrator.

## Event types

| type | fields | emit when |
|---|---|---|
| `run.start` | `objective`, `hunt` (`novelty`\|`impact`), `target`, `budget` | the journal header is written |
| `phase` | `name` (`ideation`\|`evaluation`\|`weaponization`\|`cascade`) | a phase transition is journaled |
| `claim` | `id` (forager), `lead`, `status`, `budget` | a lease in `claims.md` changes state |
| `hyp.new` | `id`, `family`, `bar` (I1–I5\|`novelty`), optional `text` | a hypothesis record is created |
| `hyp.status` | `id`, `status` (the hypothesis template vocabulary) | a hypothesis changes status |
| `probe` | `eid`, `hyp`, `verdict` (`baseline`\|`flag`\|`clean`\|`error`) | an evidence-log entry is appended |
| `anomaly` | `id`, `fingerprint` | an anomaly is registered |
| `finding` | `id`, `bar`, `class`, `hyp` | a finding record reaches `impact-proven` |
| `deposit` | `target`, `file` (`avoid`\|`known-behaviors`\|`yields`\|`open-leads`), `ref` | a trace is deposited |
| `budget` | `used`, `max` | the harness counter moves (every N probes is fine) |
| `run.end` | `outcome` | the session wraps up |

## Rules

- **IDs, statuses and counts only.** Never put request/response bytes, payloads, target secrets, captured tokens, or credentials in an event. The stream must be safe to display on a screen and to replay in a demo. `text` on `hyp.new` is the one-sentence hypothesis, nothing more.
- **Append-only.** Never rewrite lines; a correction is a new event (e.g. a later `hyp.status`).
- **Mirror, don't replace.** Every event corresponds to something already written to the journal, ledger, evidence log, finding record or commons deposit. If the stream and the markdown disagree, the markdown wins.
- **Canonical field names only.** `budget` uses `used`/`max` (not `cap`), `deposit` uses `target`/`file`/`ref` (not `dest`), `anomaly` uses `fingerprint` (not `note`). Readers may tolerate drifted aliases as a fallback, but emitting them is a defect — fix the emitter, not the reader's expectations.
- Unknown `type` values and malformed lines are ignored by readers, so a partial line from a crash mid-write is harmless.
