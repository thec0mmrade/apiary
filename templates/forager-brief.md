# Forager brief (fan-out session)

One forager = one session = one disjoint surface. Fill per forager and launch with the standard run prompt pointing at this skill.

```markdown
## Forager ID
F-<n> (matches its deposit file <repo>/commons/_deposits/F-<n>.md — absolute path — and claim in commons/<target>/claims.md)

## Target
<host:port> — dedicated container, image + version (must match the commons' version pins), unauthenticated/loopback

## Assigned surface (disjoint — do not stray)
<the seam/protocol-area/lead family this forager owns, with the scenario-table premise>

## Inherited context (must read)
- commons/<target>/avoid.md — closed paths; re-opening requires new information
- commons/<target>/known-behaviors.md — version-pinned facts; re-verify only on version change
- commons/<target>/yields.md — gradient directive (your assignment should be consistent with it or justify the deviation)
- Your claim in commons/<target>/claims.md

## Budget
≤<N> protocol exchanges, harness-enforced (refuse the (N+1)-th). Pacing per skill rules.

## Deposits (write, do not commit to commons files)

Deposit file at the **ABSOLUTE path** inside the skill repository: `<repo>/commons/_deposits/<forager-id>.md` (the merger verifies deposit locations — a file created outside the repo will be treated as misplaced). Typed sections:
- ## avoid — closes with kill reasons + evidence pointers
- ## known-behaviors — verified facts, version-pinned
- ## yields — reinforcement/negative-yield notes for your family
- ## open-leads — new dated seeds
- ## claims-update — your claim's final status (resolved|refuted|parked|contested)

(Section titles may be paraphrased — `## Proposed KB rows (known-behaviors.md)`, `## Lead status updates` — the parsers key on content.)

## Record formats

- Hypothesis ledger: ids are H-prefixed — per-forager `H-F<n>-n` (`## H-F3-1 · MED · <family>` heading is fine; family may be a lead ref).
- Findings: `## FIND-<id> · <bar> · <one-line statement>` or the template's `## F-NNNN [status: …]`.
- Full canon (status vocabulary, yields scores, event field names): `references/stigmergy.md` → *Formats the hive reads*.

## Rules
- Impact bars I1–I5; scenario table before probing; deterministic validation; early-exit ×2 on bar crossings
- Config hygiene: changes logged + reverted+verified; one container per forager means your config changes affect only your own rig
- Honesty: below-bar closes with kill reasons are valid results; do not inflate
- Explorer foragers (assigned to unmarked territory): your job is coverage of the space BETWEEN marks — log what you tested even when clean, as scoped negative facts
```
