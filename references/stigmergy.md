# Stigmergy — the trace protocol

Indirect coordination through deposits in a shared environment: no agent ever communicates with another; agents act, deposit traces, and later agents are stimulated by what they find. This reference defines the security-ideation skill's stigmergic medium: **the commons**, a cross-project pheromone field that every research run reads and writes.

## Why

Research runs repeatedly pay the same rediscovery tax: Session A re-derives known classes, Session B re-establishes documented behaviors, closed candidates get re-opened, and anomalies get re-found. The source research's own biggest stated regret — anomaly patterns hardcoded instead of "importable data" — is a missing stigmergic medium. The commons turns every run's output into the next run's environment.

## The trace taxonomy

Four trace types, four files per target in `commons/<target>/`:

| Type | File | Pheromone analog | Content |
|---|---|---|---|
| **Marks** | `known-behaviors.md` | food-source locations | Verified facts about the target: behaviors confirmed by evidence, environment facts, fingerprint registry entries. Positive knowledge. |
| **Signposts / aversion marks** | `avoid.md` | repellent deposits | Closed paths with kill reasons: refuted hypotheses, below-bar closes, precondition-impossible leads. Negative knowledge — as valuable as positive. |
| **Gradients** | `yields.md` | trail strength | Fragment-family → finding counts. Which corpus regions *produced* results, so ideation samples proportionally — a concentration gradient toward productive seams. |
| **Landmarks** | `open-leads.md` | distant beacons | Dated, unworked seeds: dormant leads, cascade-queue items, anomalies not yet characterized. |

## Deposition protocol (how to write)

Every deposit must be:

- **Typed** — into the correct file; a fact is not a lead, a kill reason is not a behavior.
- **Falsifiable data, not narrative** — "T-03 RESTORE bitmap deserializer: validation chain rejected 17/17 malformed variants (E-B-005..010)" is a pheromone. "Lab 1 failed because of X, so prefer Y" is a spoiler. The commons must be readable by a fresh agent as *environment*, not as *someone's opinion*.
- **Provenance-stamped** — evidence IDs, source file:line, or run identifiers, so any trace can be re-verified.
- **Dated from the harness** — provenance dates come from the run harness/journal clock, never agent recall. Two campaign deposits carried agent-recalled dates wrong by 1–2 days; a wrong date corrupts the decay semantics that leads depend on.
- **Supersede by editing** — when a new fact supersedes an old trace, edit the old entry to link forward (`superseded → see …`) instead of appending a contradiction. Co-existing contradictory entries are a field-integrity defect (observed: a stale "pinning needs ≳2000 unread commands" line surviving alongside the bytes-governed section that refuted it).
- **Deposited in the right tree** — deposit files are created inside the skill repository, at absolute paths; mergers verify locations before folding.

### Formats the hive reads (the agent-format canon)

These shapes are what the live dashboard's parsers accept — taught here, not just implemented (each was absorbed from observed agent drift, rounds 2026-12-08):

- **Record ids are typed**: hypotheses are H-prefixed (`H-0007-003`, batch `HP-1`, per-forager `H-F3-1`); findings use the template form `F-NNNN` or the live `FIND-*` (`FIND-4`, `FIND-F2-D1`). Section headings that merely look like ids (`## Duplicate-observation reinforcement`) are not records.
- **Finding headings carry the impact bar**: either the body field (`**Impact bar**: I5 …`) or inline in the heading (`## FIND-4 · I5 · <one-line statement>`). Title keywords map to statuses (`REFUTED`/`protective` → refuted).
- **Yield scores** (gradients) use a fixed vocabulary in either form: table (`| family | results | crossings |`) or scored bullet `- <family>: HIGH (2 findings)` — scores `LOW | MED | HIGH` with optional qualifiers (`VERY HIGH`, `LOW-MED`); the crossings count is the number of I-bar mentions (I1–I5) in the entry.
- **Claims tables** may rename columns as long as intent survives: `forager` for `claimed by`, `budget sub-cap` for `budget`, multiple per-round tables in one ledger.
- **Deposit section titles may be paraphrased** (`## Proposed KB rows (known-behaviors.md)`, `## Lead status updates`, `## New leads …`) — the typed-sections rule is about *content*, not the exact heading.
- **Heartbeat events use canonical field names only** (`templates/events.md`): `cap` is not `max`, `dest` is not `file`, `note` is not `fingerprint`. Readers tolerate the aliases; emitters must not rely on them.

### Reinforcement

When a trace *leads to a result*, strengthen it: increment its yield count, re-confirm its fact against the current target version, extend the provenance chain. Findings that derive from a fragment family increase that family's gradient (the cascade's "findings-as-inspiration," made mechanical).

### Decay

- **Open leads carry dates.** A lead unworked across two target-version increments, or six months, is marked stale (moved to a decayed section) rather than kept fresh forever.
- **Known behaviors are version-pinned.** A fact verified against Redis 8.12 is a strong trail for 8.x; it weakens (re-verify on reuse) for 9.x. Unworked leads also decay per run: an item bypassed twice for the same kill reason moves to avoid.

### Aversion

Closed-with-kill-reason candidates deposit into `avoid.md` and are consumed as rule-outs by the next ideation session. Aversion marks are the highest-value deposits in the commons — they are the only thing that converts other agents' *failures* into your *head start*.

## Consumption protocol (who reads what, when)

| Phase | Reads | Writes |
|---|---|---|
| Session A (ideation) | `avoid.md` (as inherited rule-outs — no re-derivation tax), `yields.md` (corpus sampling weights), `known-behaviors.md` (what's already established) | `yields.md` (deposit new fragment families), nothing else |
| Session B (evaluation) | `known-behaviors.md` (pre-warmed environment model), `open-leads.md` (priority seeds) | `known-behaviors.md` (new verified facts), `avoid.md` (closes), `yields.md` (reinforcement) |
| Cascade | everything, as interrogation material | `open-leads.md` (new seeds, dated) |

## Media separation (the anti-contamination rule)

Traces bias behavior; that is their function — and their failure mode. The lab-2 contamination incident in the validation campaign (a narrative trace leaking prior lessons into a later run's fresh evaluation) is the canonical example. Therefore:

1. **Commons entries are data, never stories.** No narrative post-mortems, no "lesson learned" prose — those belong in run journals and reference files. The commons states *what is known, what is closed, what is open* — not *how it felt*.
2. **Benchmark/evaluation media start clean.** A session whose purpose is to measure an agent's independent capability must not smell the trail (the spoiler rule). The commons is for *production research runs*, and the blueprint's objective-type step must state which medium the session is using.
3. **Provenance is the antidote to contamination**: every deposit cites evidence, so a suspicious trace can be re-verified rather than trusted or ignored.

## Scope rule for aversion marks (added 2026-12-05, from the A/B comparison)

Aversion marks must state the **scope of their evidence**. The memcached `avoid.md` entry "every output channel escapes" was true for the channels the campaign tested and false for `stats cachedump` — and the warm arm, trusting the mark, skipped the one channel where a new finding lived, while the cold arm (no commons) found it. Rules:

1. An aversion mark is only as strong as its tested scope: write "escapes in channels X, Y (tested)" — never "escapes everywhere".
2. Consuming agents: untested channels adjacent to a closed family are **open territory**, not covered by the mark.
3. A finding found *outside* a mark's stated scope is also a correction deposit: the mark gets narrowed in the same session that exploits the gap.

## Fan-out protocol (parallel foragers)

Stigmergy's native concurrency: many foragers, one field, no coordinator messaging. Fan-out converts a ranked brief into N parallel single-purpose sessions. Rules:

1. **Work-splitting**: the orchestrator (or a Session-A brief) assigns each forager a **disjoint surface** — gradient-directed seams for exploiters, and (mandatory) at least one **explorer forager** assigned to unmarked/adjacent-to-marked territory. The scope rule (marks state their tested scope) made structural: exploration is a job, not a hope.
2. **Claims**: every assigned lead is deposited as a claim in `commons/<target>/claims.md` *before* foragers launch — `lead / claimed-by / claimed-at / status (claimed|in-progress|resolved|refuted|parked) / budget`. Leases use the decay semantics: a claim with no deposit at expiry is stale and re-claimable.
3. **Isolation**: one container per forager (identical image/version, distinct ports); foragers never share live state. Config hygiene applies per forager.
4. **Deposits**: foragers do NOT edit commons files directly (concurrent writers clobber). Each writes a **per-forager deposit file** — `commons/_deposits/<forager-id>.md` — with typed sections (`## avoid`, `## known-behaviors`, `## yields`, `## open-leads`, `## claims-update`), each entry falsifiable + provenance-stamped. **Deposit paths must be ABSOLUTE** and the file must be created inside the skill repository — briefs that hand foragers relative paths have produced deposits to the wrong tree (working-directory root, observed in the NATS cross-transfer session).
5. **Merge**: a merger (human, or a fresh reconciler session) folds deposits into the commons with the **evidence-first rule**: contradictory observations are re-verified or downgraded to `contested` — never last-writer-wins. Duplicate observations reinforce (yield +1). **The merger verifies deposit locations before folding** (deposits found outside the repo are relocated and the path defect recorded).
6. **Budget envelope**: the envelope caps the sum; each forager's harness enforces its own sub-cap. A forager that exhausts early deposits and stops (early-exit rules apply per forager).
7. **Rediscovery guard**: every forager consumes `avoid.md` + `known-behaviors.md` as inherited rule-outs — fan-out multiplies foragers, not rediscovery.
8. **Event stream (optional)**: each forager may append `events-<forager-id>.jsonl` in its own run directory (`templates/events.md`), mirroring its journal and claim transitions, so the fan-out can be monitored live. It is never a deposit and never merged into the commons.

### Forager brief template
See `templates/forager-brief.md`.

## Scope rules

- The commons is per-target or per-protocol (`redis/`, `memcached/`, `http-desync/`, `generic/`). Generic holds methodology-level deposits that apply across targets (recurring verifier-artifact classes, harness patterns).
- The commons lives with the skill (published), not with test runs (unpublished) — it contains *distilled* traces only. Raw evidence stays in run directories; the commons holds their conclusions with provenance pointers.
- Depositing is part of the loop, not a cleanup step: cascade without deposition is a broken pheromone cycle — the next forager finds nothing.
