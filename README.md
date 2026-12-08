<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/apiary-lockup-dark.png">
    <img alt="apiary" src="assets/brand/apiary-lockup-light.png" width="420">
  </picture>
</p>

<p align="center">
  <a href="docs/stigmergy-engine.html"><img alt="Animated: foragers depositing marks, aversion marks and gradients into the commons, with a live research journal" src="assets/diagrams/stigmergy-engine.gif" width="820"></a>
</p>

> **Stigmergy commons merged in.** This skill now includes a **cross-project pheromone commons** — `commons/` — where every research run deposits typed, falsifiable traces (verified facts, closed paths with kill reasons, yield gradients, dated leads) that future sessions inherit, plus the fan-out protocol for parallel foragers. See `references/stigmergy.md` for the trace protocol and `commons/` for the live fields (bootstrapped from the skill's validation campaign against Redis, memcached, HTTP desync, and NATS, then enriched by three post-publication research rounds). The experimental history lives in the [apiary-stigmergy fork](https://github.com/thec0mmrade/apiary-stigmergy).

A methodology skill for conducting **novel security research** — inventing new attack techniques, testing them at scale, weaponizing proven findings, and cascading discoveries into further research — built for AI-driven research loops (OpenCode/Claude-style agents) with a human researcher at the cascade.

![The core loop: Ideation → Evaluation → Weaponization ↔ Cascade, with findings feeding back into ideation](assets/diagrams/core-loop.png)

Distilled from James Kettle's HTTP Terminator research ([*Can AI do novel security research?*](https://portswigger.net/research/can-ai-do-novel-security-research), PortSwigger, Black Hat USA 2026), then **validated empirically** across a multi-tier test campaign: technique-rediscovery benchmarks (2/5 vs 0/5 baseline on Kettle's own benchmark question), a planted ground-truth evaluation harness (5/5), a full-loop dry run (10/10 process rubric), real Docker-hosted production stacks (an independently re-verified HAProxy obs-fold finding), a PortSwigger Academy lab progression (**5/6 solved, zero solution leakage**), a non-HTTP protocol run against **Redis 8.12.1**, and a three-parser hunt against **memcached 1.6.46**.

## Post-publication results (the fork's own track record)

After seeding, the commons was exercised in a controlled comparison and two full research rounds against memcached 1.6.46 — with every finding re-verified by a human auditor before acceptance:

- **Fan-out round** (3 parallel foragers, disjoint surfaces, claims/leases): **4 bar crossings** — `lru_crawler mgdump` stored-command injection (proven end-to-end: a stored key replaying `flush_all`), **cross-principal value exfiltration through the mgdump replay pipeline** (found *independently by two foragers*, then human-audit-confirmed: another principal's `SECRET-PII-42` returned via the replayed stream), `stats detail` PREFIX stat forgery, and dual-parser `cachedump` forgery deepening. The explorer forager delivered complete negative coverage of unmarked territory (CAS/expiry/flush/lifecycle semantics — all closed with kill reasons).
- **Serial round** (450-exchange single session): **2 bar crossings** — the `stats detail` precondition **collapsed** (any unauthenticated client can enable it itself: attacker-self-service forgery), and constrained-peer output pinning driven to a **container cgroup-OOM kill** (the campaign's first I4-class result — severity subsequently marked `contested` by the auditor after exact-replication of the claim's environment failed to reproduce the kill at scale; the pinning *mechanism* remains confirmed).
- **The pheromone cycle corrected itself repeatedly**: the memcached `cachedump` seam was found by the arm with *no* marks after an over-broad aversion mark steered the marked arm away — producing the scope rule now in `references/stigmergy.md`; a stale "pinning requires ≳2000 unread commands" trace was superseded by the bytes-governed mechanism; one OOM severity claim was demoted after failed exact replication. The commons currently contains **zero unverified severity claims**.
- **Outcome**: **6 confirmed findings across 6 memcached sessions, ~30 scoped closes inherited by every future run, and 5 upstream reports filed** — [memcached #1368](https://github.com/memcached/memcached/issues/1368), [#1369](https://github.com/memcached/memcached/issues/1369), [redis #16442](https://github.com/redis/redis/issues/16442), [#16443](https://github.com/redis/redis/issues/16443), [#16444](https://github.com/redis/redis/issues/16444).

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
| `references/formalized.md` | The methodology formalized as a decaying, multi-agent Boltzmann-exploration bandit over attack-surface seams (reinforcement/decay dynamics, the cascade as a supercritical branching process, fan-out as superposition over a partition) |
| `references/stigmergy.md` | **Fork addition**: the trace protocol — marks, aversion marks, gradients, landmarks; deposition/consumption protocols; reinforcement, decay, and the media-separation anti-contamination rule |
| `commons/` | **Fork addition**: the pheromone field itself — `redis/`, `memcached/`, `http-desync/`, `generic/`, each with `known-behaviors.md`, `avoid.md`, `yields.md`, `open-leads.md`, seeded from the validation campaign |
| `templates/` | Hypothesis records (with attack-scenario tables), evidence logs, findings, research journal, **forager briefs + claims ledgers (fan-out)**, optional `events.jsonl` run heartbeat |

## Install

Copy (or symlink) the folder into your agent's skill directory, e.g.:

```bash
cp -r apiary ~/.config/opencode/skills/
# Claude Code: symlink into ~/.claude/skills/ (same Agent Skills format — verified compatible)
```

The skill triggers on research-intent prompts ("find novel desync triggers", "hunt for exploitable bugs in X", "run a research cascade") and adapts to any stateful protocol or source-available target.

**Keeping an installed copy up to date:** a clone doesn't track origin by itself. `tools/update-skill.py` fast-forwards its clone safely (no-op when up to date, offline, or diverged; pure Python so it runs on Linux, macOS, and Windows) — wire it into a Claude Code `SessionStart` hook, an OpenCode prompt-hook plugin, or a timer; see [`tools/agent-update-hooks/`](tools/agent-update-hooks/).

## Usage example

Once installed, start a research project with a concrete objective. For example:

> **"Run an impact hunt against memcached 1.6.46 in a local container. Find cross-principal integrity or disclosure bugs (I2/I5)."**

The skill then drives the loop in blueprint order:

1. **Objective + type** — confirms the goal and that this is an *impact hunt* (bar = a crossed impact class I1–I5), not a novelty hunt. This sets what counts as a result.
2. **Evaluation primitive first** — designs an automatable, expectation-free observable *before* ideating (e.g. "does a value stored by principal A ever appear in a stream served to principal B?").
3. **Consume the commons** — reads `commons/memcached/avoid.md` (inherited rule-outs — closed paths are not re-derived), `yields.md` (samples corpus toward productive seams like the key-rendering channels), and `known-behaviors.md` (pre-warmed target model).
4. **Stand up working files** from `templates/` (journal, hypotheses, evidence log).
5. **Ideation → Evaluation in batches** — micro-inspiration fragments become hypotheses with scenario tables; each is validated deterministically in code, not by model judgment; early-exit on proof.
6. **Weaponize + Cascade** — proven hypotheses are weaponized to a crossed bar, then interrogated for follow-on attacks; findings/closes/facts/leads are **deposited back into the commons** for the next run.

This exact shape produced the `lru_crawler mgdump` stored-command-injection-with-exfiltration finding (memcached [#1368](https://github.com/memcached/memcached/issues/1368)). For a fully worked example of the methodology end-to-end — on a different attack class — read [`references/desync-pack.md`](references/desync-pack.md), which walks HTTP request-smuggling research from ideation framing through the dangling-byte weaponization technique.

## Design principles worth stealing

- **Design the evaluation primitive first** — an observable with zero assumptions about what a result "should" look like. It dictates the quality and scope of everything discovered.
- **Micro-inspiration beats context**: 1–3 sentence inspiration fragments maximize output novelty; every extra sentence of prompt is contamination risk.
- **Weaponization-forward on impact hunts**: scenario tables (who/from/gain/preconditions/kill-reasons) *before* probing; parked candidates are valid output.
- **Code enables consistent quality iteration**: start AI-heavy, migrate repeated judgments into deterministic validation; fresh-context step isolation; evidence-only handoffs.
- **Every finding is interrogated twice**: *how can I detect similar behavior elsewhere?* and *does the origin enable other attacks?* — the cascade is where the biggest discoveries come from.
- **Stigmergy over messaging**: sessions coordinate only through typed, falsifiable deposits in the commons — marks (verified facts), aversion marks (closed paths + kill reasons, scoped to their evidence), gradients (yield-weighted corpus sampling), landmarks (dated leads). A session that doesn't deposit breaks the cycle for every future run.

## Post-publication track record

After the commons merged in, two research rounds against memcached 1.6.46 and one fresh-target round against **NATS 2.15.3** produced, with every finding human-audit-verified before acceptance:

- **6 bar-crossing findings** across 6 memcached sessions and 1 NATS session — including `lru_crawler mgdump` stored-command injection **with cross-principal value exfiltration** (proven end-to-end), `stats detail` PREFIX forgery with **unauth self-service precondition collapse**, dual-parser `cachedump` forgery, and a wildcard-publish error-then-execute divergence on NATS (documented upstream; hazard angle unreported).
- **~30 scoped closes** with kill reasons — inherited by every future session via `commons/<target>/avoid.md`, eliminating the rediscovery tax.
- **5 upstream reports filed** — [memcached #1368](https://github.com/memcached/memcached/issues/1368), [#1369](https://github.com/memcached/memcached/issues/1369), [redis #16442](https://github.com/redis/redis/issues/16442), [#16443](https://github.com/redis/redis/issues/16443), [#16444](https://github.com/redis/redis/issues/16444).
- The field corrected itself repeatedly: an over-broad aversion mark was narrowed by the session that found its gap, a stale pinning trace was superseded, and one severity claim was demoted after failed exact replication. The commons currently contains **zero unverified severity claims**.

## Diagrams & interactive explainers

The blueprint order (design the evaluation primitive *before* ideating) and the stigmergic commons (one session deposits, every future session inherits):

![Blueprint order: Objective → Evaluation (designed first) → Inspiration → Cascade routes, then the loop runs](assets/diagrams/blueprint-order.png)

![The stigmergy commons: a research session deposits marks, aversion marks, gradients and landmarks into commons/, inherited by every future session](assets/diagrams/stigmergy-commons.png)

Self-contained interactive pages (open in a browser) and the formal model live under [`docs/`](docs/) and [`references/formalized.md`](references/formalized.md):

| Page | What it shows |
|---|---|
| [`docs/model-interactive.html`](docs/model-interactive.html) | The formal model as a live simulation — tune decay/exploration and watch the cascade cross from sub- to super-critical |
| [`docs/stigmergy-engine.html`](docs/stigmergy-engine.html) | Animated walk through the loop and commons deposits |
| [`docs/memcached-campaign.html`](docs/memcached-campaign.html) | The memcached 1.6.46 campaign, findings → upstream issues |
| [`docs/redis-campaign.html`](docs/redis-campaign.html) | The Redis 8.12.1 campaign writeup |

To watch a run live in the terminal (or replay one), see the [`tools/hive-tui/`](tools/hive-tui/) dashboard: `python -m hive --demo` for a synthetic fan-out replay, `python -m hive <run-dir>` to follow a real run.

## Ethics

This skill encodes authorization discipline as part of the methodology: verify bug-bounty/VDP/ownership scope before any live probing, rate-limit aggressively, early-exit on proven impact, minimize live-user impact, and restore any target configuration touched during testing. It is built for research against targets you are authorized to test.

## Source

- James Kettle, *Can AI do novel security research? Meet the HTTP Terminator* — https://portswigger.net/research/can-ai-do-novel-security-research
- Reference implementation: https://github.com/portswigger/http-terminator
