<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/apiary-lockup-dark.png">
    <img alt="apiary" src="assets/brand/apiary-lockup-light.png" width="420">
  </picture>
</p>

<p align="center">
  <a href="tools/hive-tui/"><img alt="Animated: the hive dashboard replaying a demo fan-out run — all five views: Hive, Foragers, Hypotheses, Findings, Commons" src="assets/diagrams/hive-tui-demo.gif" width="820"></a>
</p>

A methodology **skill** for conducting novel security research with AI agents (OpenCode, Claude Code, …): inventing new attack techniques, testing them at scale, weaponizing proven findings, and cascading discoveries into further research — with a human researcher at the cascade.

![The core loop: Ideation → Evaluation → Weaponization ↔ Cascade, with findings feeding back into ideation](assets/diagrams/core-loop.png)

It is distilled from James Kettle's HTTP Terminator research ([*Can AI do novel security research?*](https://portswigger.net/research/can-ai-do-novel-security-research), PortSwigger, Black Hat USA 2026), then **validated empirically** before publication: technique-rediscovery benchmarks (2/5 vs 0/5 baseline on Kettle's own benchmark question), a planted ground-truth harness (5/5), a full-loop dry run (10/10 process rubric), live Docker-hosted production stacks (an independently re-verified HAProxy obs-fold finding), a PortSwigger Academy progression (5/6 solved, zero solution leakage), and non-HTTP runs against Redis 8.12.1 and memcached 1.6.46.

The fork's contribution — now merged back as the core of this repo — is a **cross-project pheromone commons**: every research run deposits typed, falsifiable traces (verified facts, closed paths with kill reasons, yield gradients, dated leads) that future sessions inherit, plus a fan-out protocol for parallel foragers. See [`references/stigmergy.md`](references/stigmergy.md) for the trace protocol; the experimental history is preserved in the [apiary-stigmergy fork](https://github.com/thec0mmrade/apiary-stigmergy).

The bee framing — **apiary**, **foragers**, the **hive** dashboard, the pheromone field — is an homage to the insect-intelligence literature, above all Lars Chittka's *The Mind of a Bee* ([Princeton UP, 2022](https://press.princeton.edu/node/46231)).

## What's inside

| Path | Purpose |
|---|---|
| `SKILL.md` | The loop, blueprint order (objective → **evaluation primitive first** → inspiration sources → cascade routes), objective-type selector (novelty hunt vs impact hunt), multi-session pipeline, hard rules |
| `references/ideation.md` | Micro-inspiration, contamination rules, prompt templates, **source-corpus ideation + docs-vs-code regression hunting** |
| `references/evaluation.md` | Expectation-free differential primitives, permutation systems, anomaly layers, non-HTTP protocol adaptation, harness discipline |
| `references/weaponization.md` | Impact-bar hunting with scenario tables, zero-false-positive validation gates, upstream disclosure packaging |
| `references/cascade.md` | The two interrogation questions, discovery-tree method, worked cascades |
| `references/stigmergy.md` | The trace protocol: marks, aversion marks, gradients, landmarks; deposition/consumption; reinforcement, decay, media-separation anti-contamination; fan-out claims/leases |
| `references/desync-pack.md` | Worked domain pack: HTTP request smuggling, ideation framing → weaponization |
| `references/technique-harvest.md` | Cascade artifact: reflection-free input-transformation techniques harvested from benchmark outputs |
| `references/formalized.md` | The methodology formalized: a decaying, multi-agent Boltzmann-exploration bandit over attack-surface seams (the cascade as a supercritical branching process, fan-out as superposition over a partition) |
| `commons/` | The pheromone field itself: `redis/`, `memcached/`, `http-desync/`, `nats/`, `minio/`, `forgejo/`, `generic/` — each with `known-behaviors.md`, `avoid.md`, `yields.md`, `open-leads.md` (plus `claims.md` where fan-out ran), seeded by the validation campaign and enriched by every run since |
| `templates/` | Hypothesis records (with attack-scenario tables), evidence logs, findings, research journal, forager briefs + claims ledgers (fan-out), optional `events.jsonl` run heartbeat |
| `prompts/` | Fill-in orchestrator prompts for recurring runs (fan-out impact/novelty hunts, solo run, campaign extension) + provenance-tracked `instances/` — the run contract in each template's fixed sections is test-enforced; every run-launching template emits the hive-TUI watch command and offers to open the dashboard in a new window (`hive.launch`) |
| `tools/` | [`hive-tui/`](tools/hive-tui/) — live/replay run dashboard · [`agent-update-hooks/`](tools/agent-update-hooks/) — keep installed copies current |
| `docs/` | Self-contained interactive explainers and campaign writeups (off the agent-facing path) |
| `CHANGELOG.md` | Release history (tags: `v1.0`–`v1.6`) |

## Install

Copy (or symlink) the folder into your agent's skill directory:

```bash
cp -r apiary ~/.config/opencode/skills/
# Claude Code: symlink into ~/.claude/skills/ (same Agent Skills format — verified compatible)
```

The skill triggers on research-intent prompts ("find novel desync triggers", "hunt for exploitable bugs in X", "run a research cascade") and adapts to any stateful protocol or source-available target.

**Keeping an installed copy up to date:** a clone doesn't track origin by itself. `tools/update-skill.py` fast-forwards its clone safely (no-op when up to date, offline, or diverged; pure Python, runs on Linux, macOS, and Windows) — wire it into a Claude Code `SessionStart` hook, an OpenCode prompt-hook plugin, or a timer; see [`tools/agent-update-hooks/`](tools/agent-update-hooks/).

## Usage example

Install, then start a research project with a concrete objective:

> **"Run an impact hunt against memcached 1.6.46 in a local container. Find cross-principal integrity or disclosure bugs (I2/I5)."**

The skill drives the loop in blueprint order:

1. **Objective + type** — confirms the goal and that this is an *impact hunt* (bar = a crossed impact class I1–I5), not a novelty hunt. This sets what counts as a result.
2. **Evaluation primitive first** — designs an automatable, expectation-free observable *before* ideating (e.g. "does a value stored by principal A ever appear in a stream served to principal B?").
3. **Consume the commons** — reads `commons/memcached/avoid.md` (inherited rule-outs — closed paths are not re-derived), `yields.md` (samples the corpus toward productive seams), and `known-behaviors.md` (pre-warmed target model).
4. **Stand up working files** from `templates/` (journal, hypotheses, evidence log).
5. **Ideation → Evaluation in batches** — inspiration fragments become hypotheses with scenario tables; each is validated deterministically in code, not by model judgment; early-exit on proof.
6. **Weaponize + Cascade** — proven hypotheses are weaponized to a crossed bar, then interrogated for follow-on attacks; findings, closes, facts and leads are **deposited back into the commons** for the next run.

This exact shape produced the `lru_crawler mgdump` finding. For a fully worked example on a different attack class, [`references/desync-pack.md`](references/desync-pack.md) walks HTTP request-smuggling research from ideation framing through the dangling-byte weaponization technique.

## Design principles worth stealing

- **Design the evaluation primitive first** — an observable with zero assumptions about what a result "should" look like. It dictates the quality and scope of everything discovered.
- **Micro-inspiration beats context**: 1–3 sentence inspiration fragments maximize output novelty; every extra sentence of prompt is contamination risk.
- **Weaponization-forward on impact hunts**: scenario tables (who/from/gain/preconditions/kill-reasons) *before* probing; parked candidates are valid output.
- **Code enables consistent quality iteration**: start AI-heavy, migrate repeated judgments into deterministic validation; fresh-context step isolation; evidence-only handoffs.
- **Every finding is interrogated twice**: *how can I detect similar behavior elsewhere?* and *does the origin enable other attacks?* — the cascade is where the biggest discoveries come from.
- **Stigmergy over messaging**: sessions coordinate only through typed, falsifiable deposits in the commons — marks (verified facts), aversion marks (closed paths + kill reasons, scoped to their evidence), gradients (yield-weighted corpus sampling), landmarks (dated leads). A session that doesn't deposit breaks the cycle for every future run.

## Results

After the validation campaign seeded it, the commons was exercised in a controlled comparison and three research rounds — two against memcached 1.6.46, one fresh-target round against **NATS 2.15.3** — with every finding re-verified by a human auditor before acceptance:

- **6 bar-crossing findings across 6 memcached sessions and 1 NATS session**, including:
  - `lru_crawler mgdump` stored-command injection **proven end-to-end, with cross-principal value exfiltration** — a stored key replaying `flush_all`, with another principal's `SECRET-PII-42` returned through the replayed stream. Found *independently by two fan-out foragers*, then audit-confirmed ([memcached #1368](https://github.com/memcached/memcached/issues/1368)).
  - `stats detail` PREFIX stat forgery, with the precondition collapsed to **unauthenticated attacker-self-service** ([#1369](https://github.com/memcached/memcached/issues/1369)).
  - Dual-parser `cachedump` forgery; a wildcard-publish error-then-execute divergence on NATS (documented upstream; hazard angle unreported).
  - Constrained-peer output pinning driven to a **container cgroup-OOM kill** — the campaign's first I4-class result, later marked `contested` after exact replication of the claim's environment failed at scale; the pinning *mechanism* remains confirmed.
- **~30 scoped closes** with kill reasons, inherited by every future session via `commons/<target>/avoid.md` — the rediscovery tax eliminated.
- **The pheromone cycle corrected itself repeatedly**: an over-broad aversion mark was narrowed by the session that found its gap (producing the scope rule now in `references/stigmergy.md`), a stale "pinning needs ≳2000 unread commands" trace was superseded by the bytes-governed mechanism, and one severity claim was demoted after failed exact replication. The commons currently contains **zero unverified severity claims**.
- **5 upstream reports filed**: memcached [#1368](https://github.com/memcached/memcached/issues/1368), [#1369](https://github.com/memcached/memcached/issues/1369); redis [#16442](https://github.com/redis/redis/issues/16442), [#16443](https://github.com/redis/redis/issues/16443), [#16444](https://github.com/redis/redis/issues/16444).

## Diagrams & docs

The blueprint order (design the evaluation primitive *before* ideating) and the stigmergic commons (one session deposits, every future session inherits):

![Blueprint order: Objective → Evaluation (designed first) → Inspiration → Cascade routes, then the loop runs](assets/diagrams/blueprint-order.png)

![The stigmergy commons: a research session deposits marks, aversion marks, gradients and landmarks into commons/, inherited by every future session](assets/diagrams/stigmergy-commons.png)

Self-contained interactive pages (open in a browser) and the formal model:

| Page | What it shows |
|---|---|
| [`docs/model-interactive.html`](docs/model-interactive.html) | The formal model as a live simulation — tune decay/exploration and watch the cascade cross from sub- to super-critical |
| [`docs/stigmergy-engine.html`](docs/stigmergy-engine.html) | Animated walk through the loop and commons deposits |
| [`docs/memcached-campaign.html`](docs/memcached-campaign.html) | The memcached 1.6.46 campaign, findings → upstream issues |
| [`docs/redis-campaign.html`](docs/redis-campaign.html) | The Redis 8.12.1 campaign writeup |

## Ethics

This skill encodes authorization discipline as part of the methodology: verify bug-bounty/VDP/ownership scope before any live probing, rate-limit aggressively, early-exit on proven impact, minimize live-user impact, and restore any target configuration touched during testing. It is built for research against targets you are authorized to test.

## Source & inspiration

- James Kettle, *Can AI do novel security research? Meet the HTTP Terminator* — https://portswigger.net/research/can-ai-do-novel-security-research
- Reference implementation: https://github.com/portswigger/http-terminator
- Lars Chittka, *The Mind of a Bee* (Princeton University Press, 2022) — the entomological grounding of the apiary metaphor: foragers, hive minds, and stigmergic fields — https://press.princeton.edu/node/46231
