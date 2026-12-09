---
name: apiary
description: Use this skill when the user wants to conduct novel security research — inventing new attack techniques, discovering novel vulnerability classes or triggers, generating research hypotheses for security topics, testing attack techniques at scale, weaponizing proven findings into reportable vulnerabilities, or cascading discoveries into further research. Triggers include "novel security research", "security ideation", "find new attack techniques", "research hypotheses", "zero-day hunting methodology", "attack class discovery", "vulnerability research project", "cascade findings", "exploitability hunt", or building an autonomous/semi-autonomous research loop. Applies to any attack surface — HTTP (desync, request smuggling, race conditions, cache poisoning, parser confusion) and equally to other stateful protocols (RESP, SMTP, binary wire protocols, DNS), file formats, or a target's own source code — against authorized targets.
---

# Security Ideation: the Ideation → Evaluation → Weaponization ↔ Cascade loop

A methodology for autonomous and human-in-the-loop *novel* security research, distilled from James Kettle's HTTP Terminator research (PortSwigger, "Can AI do novel security research?", Black Hat USA 2026). Read the reference file for whichever phase you are working in — they contain the detailed workflows, prompt templates, and worked examples this skill depends on.

## The core loop

```
   ┌────────────┐     ┌────────────┐     ┌───────────────┐     ┌─────────┐
   │  IDEATION  │ --> │ EVALUATION │ --> │ WEAPONIZATION │ <-> │ CASCADE │
   │ hypotheses │     │ prove/fail │     │  real impact  │     │   loop  │
   └─────┬──────┘     └────────────┘     └───────────────┘     └───┬─────┘
         ^                                                         │
         └────────────────── findings feed back ───────────────────┘
```

- **Ideation** — invent *hypotheses*: testable ideas that might work. Uses **micro-inspiration**. Read `references/ideation.md`.
- **Evaluation** — test hypotheses against reality to see which actually work. The **evaluation primitive is designed first** and dictates everything. Read `references/evaluation.md`.
- **Weaponization** — turn a proven hypothesis into proven security impact on a specific target. Read `references/weaponization.md`.
- **Cascade** — interrogate every discovery to fuel the next round of ideation. This is where the biggest discoveries come from. Read `references/cascade.md`.

## Non-negotiable design order (the blueprint)

When starting any research project, define these four things **in this order**:

1. **Objective** — one concrete research goal. e.g. "discover novel race condition patterns", "find new HTTP desync triggers". Not "hack X".
2. **Evaluation strategy** — *design and implement this first*, before ideation. A weak evaluation primitive derails the entire project; every finding will drown in false positives or be invisible.
3. **Inspiration sources** — the corpus you'll fragment for micro-inspiration (RFCs, docs, mailing lists, bug trackers, StackOverflow — and, when available, the **target's own source code**; see `references/ideation.md`). **Consume the stigmergic commons first**: `commons/<target>/avoid.md` is your inherited rule-out list (closed paths need no re-derivation) and `yields.md` weights corpus sampling toward productive seams — see `references/stigmergy.md`.
4. **Cascade routes** — how findings, anomalies, and their origins feed back into Ideation. **Deposition is mandatory**: a cascade that doesn't write to the commons is a broken pheromone cycle — findings reinforce `yields.md`, closes deposit `avoid.md`, verified facts go to `known-behaviors.md`, unworked seeds to `open-leads.md` (dated).

**Choose the objective type explicitly — it sets the bar everything is measured against:**

- **Novelty hunt**: the bar is *new knowledge* — a technique, class, or behavior not in the rule-out list. Expect robustness/conformance-class findings; that is a valid outcome, and severity triage happens afterward.
- **Impact hunt**: the bar is *demonstrated harm*, enumerated as checkable impact classes (e.g. I1 authorization/ACL breach · I2 information disclosure · I3 memory corruption/crash · I4 persistent resource exhaustion · I5 cross-client/cross-principal integrity) — with below-the-bar behaviors explicitly ruled out at the start. A finding counts only when it crosses a bar; a below-the-bar close with a good kill reason is a valid result. On impact hunts, weaponization starts before probing: every hypothesis gets a **scenario table** (who can trigger / from where / what they gain / preconditions / kill reasons) — see `references/weaponization.md`. Candidates whose best scenario is self-DoS get parked without spending probe budget.

## Hard rules for every phase

1. **Authorization**: only evaluate or weaponize against targets you are authorized to test (bug bounty program, VDP, owned/lab systems, explicit permission). Verify scope before the first live request. When authorization is unclear or absent, restrict work to lab environments or stop and ask the user.
2. **Be a good guest on live targets**: rate-limit aggressively (stay under ~1 request/second per domain), early-exit once impact is proven rather than escalating further, and prefer techniques that minimize live-user impact. Never run high-volume or destructive techniques against production systems without explicit user confirmation that scope allows it.
3. **Log the full discovery chain**: every finding records its inspiration fragment, hypothesis, evidence, and cascade lineage in the journal. The chain is what makes the cascade work — and what makes reports credible.
4. **Use the templates** in `templates/` for hypothesis records, evidence logs, findings, and the research journal. Create the working files at research start, not mid-flight.
5. **Target config hygiene**: any configuration change to a target (users, settings, limits, flags) must be logged in the journal and reverted before wrap-up; prefer runtime-only changes. Leave no persistent test artifacts behind.
6. **Public, irreversible actions under the user's identity require an explicit in-the-moment confirmation** — before posting, filing, publishing, or submitting anything externally, state exactly what will be posted, where, and under whose name, and wait for a yes. A prior instruction that plausibly covers the action is not consent for an irreversible public act; instruction ambiguity is not consent for irreversibility.

## How to run the loop

### Start of a project
1. State the objective; get user confirmation.
2. Design the evaluation primitive with the user. Answer: *what observable would prove a hypothesis true, with zero assumptions about what the result "should" look like?* If you cannot design an automatable, expectation-free observable, tell the user — the topic may be unsuitable for this methodology.
3. Stand up the journal and templates, and start an `events.jsonl` heartbeat (`templates/events.md`: IDs, statuses and counts only; canonical field names only) — it is how the run is watched live and replayed. Record-format canon (ids, heading shapes, status vocabulary, yields scores): `references/stigmergy.md` → *Formats the hive reads*.
4. Assemble the inspiration corpus and fragment it.
5. Begin ideation → evaluation batches (see phase references).

### During the project
- Run Ideation and Evaluation in batches; never let untested hypotheses pile up unbounded — dedupe and normalize the pool continuously.
- When Evaluation proves a hypothesis: Weaponize it (if impact isn't already proven), then Cascade on it (always). Cascade feeds both new hypotheses into Evaluation directly and new micro-inspiration into Ideation.
- When Evaluation flags an *anomaly* (unexpected behavior that isn't the target class): log it, add the anomaly pattern as data to the anomaly-detection layer, and Cascade on it. Anomalies are often worth more than confirmed findings — the paper's biggest discoveries (Response Forking, Shared-Parser Confusion, a CVE in Apache Traffic Server) all began as anomalies.
- Iterate AI vs Code vs Human: start AI-heavy to move fast, then progressively replace AI judgment with deterministic code wherever the same judgment repeats. Code enables consistent quality iteration; AI enables novel connections. Keep both.

### Honesty discipline (prevents self-deception)
- Validation of success is **deterministic code where possible**, never the model's own judgment of a response.
- Each pipeline step runs with **fresh context**, receiving only evidence and scripts — never prior reasoning. This stops bad conclusions from contaminating later steps.
- Track false positives ruthlessly. At research scale, a 1% false-positive rate means noise drowns signal.

### Multi-session pipeline (when one context window isn't enough)

Long-running hunts work best as a session pipeline with fresh-context handoffs:

- **Session A — ideation only, zero probes.** Assemble the inspiration corpus (specs, docs, target source), fragment it, generate hypotheses with scenario tables, rank. Deliverable: a ranked candidate brief with observables and probe sketches.
- **Session B — evaluation + weaponization.** Fresh context; inputs are the brief, journal, and evidence ONLY. Probe against the bar; validate deterministically; early-exit on proof.
- **Session C — cascade/remainder.** Whatever budget or discoveries leave untested; new seeds feed the next Session A.

The session boundary is the contamination firewall: ideation context never mixes with probing context, and every handoff is files-only (brief + journal + evidence), never raw reasoning.

### Fan-out mode (parallel foragers)

When a ranked brief has more viable leads than one session can work, the orchestrator splits it across N parallel forager sessions: disjoint surfaces, one container each, claims pre-deposited in `commons/<target>/claims.md`, deposits into per-forager files merged afterward with the evidence-first rule. At least one forager must be an **explorer** assigned to unmarked/adjacent-to-marked territory — the scope rule made structural. Full protocol: `references/stigmergy.md` (fan-out section) + `templates/forager-brief.md`. A fill-in prompt for the orchestrator session lives in `prompts/fanout-impact-hunt.md` (prompt library: `prompts/README.md`).

### Stigmergic commons

The `commons/` directory is the skill's cross-project pheromone field: `marks` (verified facts), `aversion marks` (closed paths + kill reasons), `gradients` (yield-weighted corpus sampling), and `landmarks` (dated open leads) per target/protocol. Sessions are stimulated by deposits, never by inter-agent messages; the phase-by-phase read/write protocol, reinforcement/decay semantics, and the media-separation rule (commons entries are typed falsifiable data, never narrative) are defined in `references/stigmergy.md`.

### Human-in-the-loop leverage point
Autonomous cascades are viable but limited. The single highest-leverage place for the human researcher is **the Cascade** — analyzing findings, forming theories, and pushing beyond the attack class ("you're not thinking big enough"). When cascading, surface findings to the user with the two interrogation questions (see `references/cascade.md`) rather than only generating autonomously.

## Suitability check: is a topic right for this methodology?

Good fit (AI-amplifiable):
- The decisive observable can be captured automatically (response diffs, timing, crash logs, code-review-then-black-box confirmation).
- Large hypothesis space that enumerates cheaply.
- Inspiration corpus exists in text (specs, RFCs, docs, issues).

Poor fit (choose manual research, or minimize AI exposure):
- Evaluation requires taste, long manual lab sessions, or physical access.
- The valuable findings live below the noise floor of any automatable observable.

If the user wants to avoid collisions with AI-driven researchers on a topic, the advice from the source research is: pick a topic where automated evaluation is extremely difficult.

## Domain pack

For HTTP desync / request smuggling research, read `references/desync-pack.md` — it contains the worked example of the whole methodology (known-class rules-out, the contamination primitive, RQP, the dangling-byte technique, stacked-response problem, clean-vs-dirty probes).

## Supplementary references

- `references/formalized.md` — the methodology formalized as a decaying, multi-agent Boltzmann-exploration bandit over attack-surface seams: reinforcement/decay dynamics (why stale traces are superseded and over-broad aversion marks erode), ideation as masked Boltzmann sampling over the un-walled search space, the evaluation primitive as a hypothesis test (why `q ≪ π` forces designing it first), the cascade as a supercritical branching process, and fan-out as superposition over a partition. Read it for the *why* behind the blueprint's design order; the operational detail stays in the phase references above.
- `references/technique-harvest.md` — a cascade artifact: reflection-free input-transformation detection techniques harvested from benchmark trial outputs (organized by oracle family, with convergence markers). Use it as (a) a rule-out/known-technique list for that research area, and (b) an example of what a harvest pass looks like.
- The skill was validated across a multi-tier test campaign (a planted ground-truth lab fixture for the evaluation primitive, a technique-rediscovery benchmark against the source research's own question, a PortSwigger Academy lab progression, and real-protocol hunts). The test suite is not distributed with this repository — the references above are self-contained — but the validation approach is reproducible: plant flaws you control, verify the primitive flags them and stays silent on controls, and measure the loop's solve rate against binary ground truth.

## Source

The methodology is distilled from: James Kettle, "Can AI do novel security research? Meet the HTTP Terminator" (PortSwigger Research, 2026) — https://portswigger.net/research/can-ai-do-novel-security-research — with reference implementations at https://github.com/portswigger/http-terminator
