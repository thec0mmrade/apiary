# Research journal

The project's memory. Everything the loop needs after context resets lives here: the blueprint, the running rule-out list, anomalies, cascade decisions, and open questions. Update at every phase transition — this file is what a fresh-context step reads to continue the work.

## Project header

```markdown
# Journal: <project title>
- **Objective**: <one concrete goal>
- **Authorization**: <programs/VDP/lab scope; which targets are in scope; verified on: date>
- **Evaluation primitive**: <one-paragraph description of the expectation-free observable>
- **Inspiration corpus**: <sources> → <N> fragments → <M> unique hypotheses so far
- **Cascade routes**: <which findings/anomalies feed back where>
- **Harness bugs found**: <list — fix them, your best ideas may be stuck behind them>
```

## Running sections

```markdown
## Rule-out list (grows over time)
- <known technique 1>
- <known technique 2>   ← reason, if useful

## Anomaly layer (fingerprint registry — data, not code)
- text/binary-blend            → memory-leak hint        [added 2026-12-04]
- double-html                  → second-response hint
- inline-headers               → second-response hint
- clean-double-response        → desync-prone, high value
- varying-status-on-repeat     → nondeterministic behavior hint

## Open anomalies (unresolved flags worth investigating)
- A-0003: <description> — status, next step

## Cascade decisions
- 2026-12-04: F-0002 → new probes P-* into evaluation queue; concept "Shared-Parser
  Confusion" surfaced to human for validation.

## Discoveries & theories (human-in-the-loop log)
- <what we now believe, and why — dated>

## Lessons / harness bugs
- <e.g. "dual-CL requests were being mangled — fixed; unleashed months of backlog">

## Next actions
- <prioritized queue>
```

## Rules

- **Fresh-context recovery**: any new session/step should be able to resume from this file plus the evidence log alone.
- **Date everything.** The discovery chain's value comes from ordering.
- Record **negative results** with reasons (the RQP-enhancement sub-loop where only the dangling-byte hypothesis survived is exactly the kind of result future-you needs).
- Keep the rule-out list and anomaly registry as the *first* thing read before each ideation/evaluation batch.

## Commons deposits (see `references/stigmergy.md`)

- Closed candidates → `commons/<target>/avoid.md`; verified facts → `known-behaviors.md`; fragment-family yields → `yields.md`; new unworked seeds → `open-leads.md` (dated).
- Record here what was deposited, where, and any marks narrowed — deposition is mandatory at cascade; a session that doesn't deposit breaks the cycle for every future run.
