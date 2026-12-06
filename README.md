# security-ideation — stigmergy fork

> **This is the stigmergy fork** of [security-ideation](https://github.com/thec0mmrade/security-ideation): the same methodology plus a **cross-project pheromone commons** — `commons/` — where every research run deposits typed, falsifiable traces (verified facts, closed paths with kill reasons, yield gradients, dated leads) that future sessions inherit. See `references/stigmergy.md` for the trace protocol and `commons/` for the seeded fields (bootstrapped from the skill's validation campaign against Redis, memcached, and HTTP desync).

A methodology skill for conducting **novel security research** — inventing new attack techniques, testing them at scale, weaponizing proven findings, and cascading discoveries into further research — built for AI-driven research loops (OpenCode/Claude-style agents) with a human researcher at the cascade.

```
   ┌────────────┐     ┌────────────┐     ┌───────────────┐     ┌─────────┐
   │  IDEATION  │ --> │ EVALUATION │ --> │ WEAPONIZATION │ <-> │ CASCADE │
   │ hypotheses │     │ prove/fail │     │  real impact  │     │   loop  │
   └─────┬──────┘     └────────────┘     └───────────────┘     └───┬─────┘
         ^                                                         │
         └────────────────── findings feed back ───────────────────┘
```

Distilled from James Kettle's HTTP Terminator research ([*Can AI do novel security research?*](https://portswigger.net/research/can-ai-do-novel-security-research), PortSwigger, Black Hat USA 2026), then **validated empirically** across a multi-tier test campaign: technique-rediscovery benchmarks (2/5 vs 0/5 baseline on Kettle's own benchmark question), a planted ground-truth evaluation harness (5/5), a full-loop dry run (10/10 process rubric), real Docker-hosted production stacks (an independently re-verified HAProxy obs-fold finding), a PortSwigger Academy lab progression (**5/6 solved, zero solution leakage**), a non-HTTP protocol run against **Redis 8.12.1** (three filing-ready upstream findings, including a cross-principal push-injection issue, plus a source-confirmed docs-vs-implementation divergence), and a three-parser hunt against **memcached 1.6.46** (an independently verified logger-thread socket-consumption defect that silently destroys pipelined commands, plus a measured cross-principal cache-eviction finding — four upstream drafts total).

## What's in the skill

| File | Purpose |
|---|---|
| `SKILL.md` | The loop, blueprint order (objective → **evaluation primitive first** → inspiration sources → cascade routes), objective-type selector (novelty hunt vs impact hunt), multi-session pipeline, hard rules |
| `references/ideation.md` | Micro-inspiration, contamination rules, prompt templates, **source-corpus ideation + docs-vs-code regression hunting** |
| `references/evaluation.md` | Expectation-free differential primitives, permutation systems, anomaly layers, non-HTTP protocol adaptation, harness discipline |
| `references/weaponization.md` | Impact-bar hunting with scenario tables, zero-false-positive validation gates, upstream disclosure packaging |
| `references/cascade.md` | The two interrogation questions, discovery-tree method, worked cascades |
| `references/desync-pack.md` | Worked domain pack: HTTP request smuggling |
| `references/technique-harvest.md` | Cascade artifact: reflection-free input-transformation techniques harvested from benchmark outputs |
| `references/stigmergy.md` | **Fork addition**: the trace protocol — marks, aversion marks, gradients, landmarks; deposition/consumption protocols; reinforcement, decay, and the media-separation anti-contamination rule |
| `commons/` | **Fork addition**: the pheromone field itself — `redis/`, `memcached/`, `http-desync/`, `generic/`, each with `known-behaviors.md`, `avoid.md`, `yields.md`, `open-leads.md`, seeded from the validation campaign |
| `templates/` | Hypothesis records (with attack-scenario tables), evidence logs, findings, research journal |

## Install

Copy (or symlink) the folder into your agent's skill directory, e.g.:

```bash
cp -r security-ideation ~/.config/opencode/skills/
```

The skill triggers on research-intent prompts ("find novel desync triggers", "hunt for exploitable bugs in X", "run a research cascade") and adapts to any stateful protocol or source-available target.

## Design principles worth stealing

- **Design the evaluation primitive first** — an observable with zero assumptions about what a result "should" look like. It dictates the quality and scope of everything discovered.
- **Micro-inspiration beats context**: 1–3 sentence inspiration fragments maximize output novelty; every extra sentence of prompt is contamination risk.
- **Weaponization-forward on impact hunts**: scenario tables (who/from/gain/preconditions/kill-reasons) *before* probing; parked candidates are valid output.
- **Code enables consistent quality iteration**: start AI-heavy, migrate repeated judgments into deterministic validation; fresh-context step isolation; evidence-only handoffs.
- **Every finding is interrogated twice**: *how can I detect similar behavior elsewhere?* and *does the origin enable other attacks?* — the cascade is where the biggest discoveries come from.

## Ethics

This skill encodes authorization discipline as part of the methodology: verify bug-bounty/VDP/ownership scope before any live probing, rate-limit aggressively, early-exit on proven impact, minimize live-user impact, and restore any target configuration touched during testing. It is built for research against targets you are authorized to test.

## Source

- James Kettle, *Can AI do novel security research? Meet the HTTP Terminator* — https://portswigger.net/research/can-ai-do-novel-security-research
- Reference implementation: https://github.com/portswigger/http-terminator
