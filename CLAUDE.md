# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

`apiary` is a **published Agent Skill** (Claude Code / OpenCode format), not a software project. There is no build, no test runner, and no application to run — the "code" is methodology prose plus a structured data store. The skill teaches an AI-driven *novel security research* loop (Ideation → Evaluation → Weaponization ↔ Cascade) and carries a cross-session "stigmergic commons" of research traces.

The repo is consumed by copying/symlinking the folder into an agent's skill directory (`~/.claude/skills/`, `~/.config/opencode/skills/`). `SKILL.md`'s YAML frontmatter (`name`, `description`) is what makes the skill trigger — treat the `description` as load-bearing; edits to it change when the skill activates.

## Layout and reading order

- `SKILL.md` — entry point: the loop, the non-negotiable blueprint order (objective → **evaluation primitive first** → inspiration sources → cascade routes), the novelty-hunt vs impact-hunt selector, and the **hard rules** (§"Hard rules for every phase"). The hard rules are the ethical/authorization contract; do not weaken rules 1, 2, 5, or 6 without an explicit instruction.
- `references/` — one file per phase (`ideation`, `evaluation`, `weaponization`, `cascade`), plus `stigmergy.md` (the commons trace protocol), `desync-pack.md` (worked HTTP domain pack), `technique-harvest.md` (a cascade artifact), and `formalized.md` (the math model behind the method — the *why* of the blueprint order). `SKILL.md` points to these; keep those pointers accurate when renaming.
- `templates/` — working-file skeletons (`hypothesis`, `evidence-log`, `finding`, `journal`, `claims`, `forager-brief`, plus `events` — the `events.jsonl` schema; the heartbeat is expected by default at research start since v1.3). Copied at research start, not edited during a run. Record-format conventions agents may deviate on are pinned in `references/stigmergy.md` → *Formats the hive reads*; a docs↔parser conformance test (`tools/hive-tui/test/test_docs_conformance.py`) parses the templates' example blocks, so teaching a shape the parsers reject (or vice versa) fails the build.
- `prompts/` — fill-in prompts for launching recurring sessions (fan-out runs, …); templates + `instances/` with provenance. The run contract in each template's fixed sections is enforced by `test_docs_conformance.py`; don't weaken it when adding templates.
- `commons/<target>/` — the live data store (see below).
- `assets/` — presentation only, never loaded at research time: `brand/` (logo lockups/marks/icon) and `diagrams/` (rendered versions of the README's loop/blueprint/commons diagrams). `docs/` — self-contained interactive HTML explainers and campaign writeups, linked from the README. Neither directory is part of the skill's agent-facing path; don't wire them into `SKILL.md`'s load order. `tools/hive-tui/` — a Python (Textual) terminal dashboard that watches or replays a run directory (markdown working files + optional `events.jsonl`, schema in `templates/events.md`), plus `hive.launch` — the watch-window opener the run templates' *Open the hive* section invokes (GUI terminal → tmux → manual; validates the run dir's `watch-tui.sh`/`watch-tui.ps1` payload before spawning); also off the agent-facing path. Its tests live in `tools/hive-tui/test/` (not `tests/`, which the root `.gitignore` excludes).

## How to run a research project from this repo

When invoked to actually *do* research (not edit the skill), follow the blueprint in `SKILL.md` — this is the short version:

1. **State the objective and its type.** One concrete goal ("find novel desync triggers"), and pick **novelty hunt** (bar = new knowledge) or **impact hunt** (bar = a crossed impact class I1–I5). The type sets what counts as a result. Get user confirmation.
2. **Design the evaluation primitive first** — an automatable, expectation-free observable that proves a hypothesis true. If you can't design one, say so; the topic may be unsuitable.
3. **Consume the commons before ideating.** Read `commons/<target>/avoid.md` (inherited rule-outs — don't re-derive closed paths), `yields.md` (weight corpus sampling toward productive seams), and `known-behaviors.md` (pre-warmed target model).
4. **Stand up working files** from `templates/` (journal, hypothesis, evidence-log) at the start, not mid-run.
5. **Run Ideation → Evaluation in batches.** Micro-inspiration fragments (1–3 sentences); validate deterministically in code, never by model judgment; early-exit on proof.
6. **Weaponize then Cascade** every proven hypothesis, and cascade on anomalies too. **Deposition is mandatory**: write findings/closes/facts/leads back to the commons — a cascade that doesn't deposit is a broken cycle.

Verify authorization and scope before the first live request (hard rule 1), stay under ~1 req/s/domain, and revert any target config changes before wrap-up. For long hunts use the multi-session pipeline or fan-out mode (`SKILL.md` + `references/stigmergy.md`). The HTTP domain is worked end-to-end in `references/desync-pack.md`.

## The commons is append-structured data with strict typing — this is the main invariant

`commons/<target>/` (targets: `memcached`, `redis`, `nats`, `http-desync`, `minio`, `forgejo`, `generic`) holds four typed files, and the type boundary is enforced by convention, not tooling. Before editing any commons file, read `references/stigmergy.md` — it is the spec. Key rules a future editor must not break:

- **One fact, one file, by type.** `known-behaviors.md` = verified facts (marks). `avoid.md` = closed paths + kill reasons (aversion marks). `yields.md` = fragment-family → finding-count gradients. `open-leads.md` = dated, unworked seeds. A kill reason is not a behavior; a lead is not a fact.
- **Every entry is falsifiable data with provenance, never narrative.** Entries cite evidence IDs / `file:line` / run identifiers. "Lab failed because X, so prefer Y" is contamination (the media-separation rule) — that belongs in a run journal, not the commons.
- **Dates come from the harness clock, never recall** — wrong dates corrupt the decay semantics that `open-leads.md` depends on.
- **Supersede by editing the old entry to link forward** (`superseded → see …`), never by appending a contradicting line. Co-existing contradictory entries are a field-integrity defect.
- **Aversion marks must state their tested scope** ("escapes in channels X, Y (tested)", never "escapes everywhere") — see the scope rule in `stigmergy.md` §"Scope rule for aversion marks".

### Fan-out deposits

Parallel "forager" sessions never edit `commons/<target>/*` directly (concurrent writers clobber). They write per-forager files `commons/_deposits/<id>.md` with typed `## avoid` / `## known-behaviors` / `## yields` / `## open-leads` / `## claims-update` sections; a separate merge step folds them in with the **evidence-first rule** (contradictions are re-verified or downgraded to `contested`, never last-writer-wins). `commons/<target>/claims.md` is the lease ledger.

## Editing conventions

- Match the existing voice: dense, specific, provenance-stamped. Findings and facts reference concrete evidence (`E-F1-052`), source locations (`crawler.c:417-423`), and target versions (`memcached 1.6.46`). Preserve version pins — facts are version-scoped.
- The README's "track record" / "post-publication results" sections are factual claims backed by filed upstream issues (memcached #1368/#1369, redis #16442–#16444). Don't alter counts or outcomes without corresponding evidence in the commons.
- No secrets, no live-target credentials, no raw evidence dumps belong in this repo — the commons holds *distilled conclusions with provenance pointers*; raw evidence stays in (unpublished) run directories.
