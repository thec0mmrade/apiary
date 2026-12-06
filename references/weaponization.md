# Weaponization — from proven trigger to proven impact

A proven hypothesis is a research lead. It becomes a **finding** when it demonstrates real security impact on a specific target. Weaponization is that bridge.

## Impact-bar hunting (weaponization-forward)

When the objective is *exploitable* findings rather than novel behaviors (see SKILL.md, objective types), weaponization starts **before** evaluation:

- **Enumerate the impact bar** as checkable classes (authorization breach, information disclosure, memory corruption, persistent resource exhaustion, cross-client/cross-principal integrity) and rule out below-the-bar behaviors explicitly at project start.
- **Scenario table per hypothesis, before any probing**:

  | field | question |
  |---|---|
  | Who | unauthenticated client / authenticated low-priv / app acting on behalf of users / injected bytes into a shared stream |
  | From where | direct connection / app-mediated input / replayed traffic |
  | Gain | which impact bar, stated concretely |
  | Preconditions | config, auth state, victim liveness, deployment shape |
  | Kill reasons | what makes it self-DoS-only, per-connection-only, or precondition-impossible |

- **Park candidates whose best row is self-DoS** — without spending probe budget. Parked candidates stay in the ledger with kill reasons; they are valid output, not failures.
- **Aim at the highest-impact *available* bar.** On single-tenant targets, cross-client/cross-principal integrity is usually the reachable class; cross-tenant impact requires shared-infrastructure preconditions to be *real*, not hypothetical.
- **Severity honesty**: if the mechanism is a documented feature, the finding is a trust-boundary question, not a vulnerability claim — frame it that way and let upstream triage. If your audit refutes the scary version of your own finding (e.g. amplification measured at 88KB where pre-allocation would have implied 160MB), record the refutation next to the finding.

## Framing: AI vs Code vs Human

"Autonomous vs human" is the wrong axis. The productive framing is **AI vs Code vs Human**, per task:

- Start **AI-heavy** to move fast (the model writes exploit scripts end-to-end).
- As the same judgments repeat, move them into **deterministic code** to improve accuracy and speed.
- Keep the **human** for taste: theory formation, cascade jumps, and final judgment on reportability.

> "The bottom line is that code enables consistent quality iteration."

## Known-model failure modes (design around these)

From the source research, frontier models exploiting desyncs behaved like under-trained novices:

1. **Mistaking HTTP pipelining for smuggling** — seeing a second response and concluding vulnerability:
   ```
   POST / HTTP/1.1
   Content-Length: 0

   HEAD /404 HTTP/1.1       →   HTTP/1.1 200 OK …
                                HTTP/1.1 404 Not Found   ← normal pipelining, NOT a vuln
   ```
2. **Client-side connection reuse** triggering the same false positive under the hood.
3. **Giving up** when a capability they consider essential was unavailable.
4. **Semantic false positives** — e.g. confusing "poisoned a response" with "achieved Response Queue Poisoning".

Prompting alone was **ineffective** at fixing these. The fixes that worked were environmental: adjust what the agent can see and do (interface design), and validate success in code.

## The zero-false-positive pipeline

Structure weaponization as a sequence of steps separated by **validation gates**:

```
[1] Prove the trigger        → gate: deterministic evidence of desync/contamination
[2] Prove the payload        → gate: deterministic evidence of intended effect
[3] Identify victim requests → gate: fingerprint sanity checks
[4] Harvest victim response  → gate: fingerprint MUST match attack response,
                                captured by code, not asserted by the agent
[5] Package report           → human review
```

Rules:

- **Validation is deterministic code.** The agent proves the *inputs* (trigger, payload, victim requests, fingerprint, request-sending code); code evaluates whether the attack actually succeeded. In the source research this achieved **zero false positives** after iteratively closing bypasses (e.g. agents submitting a "victim fingerprint" that actually matched the attack response — blocked by adding deterministic checks).
- **Fresh context per step.** Each step runs with nothing but the **evidence and scripts** from prior steps — never the prior steps' reasoning. Bad conclusions in one step must not contaminate the next.
- **Early-exit on success.** Once impact is proven (e.g. live victim data captured), stop. This both minimizes live-user impact and avoids pointless escalation.
- **Log everything** into `templates/finding.md` with the full provenance chain (inspiration fragment → hypothesis → evidence → impact).

## Impact vs. novelty trade-off

Choose the weaponization goal deliberately:

- The *easiest* path to impact for desyncs is account hijack via JS injection (resource redirects / the HEAD technique).
- The source research deliberately chose **RQP** (stealing other users' responses) instead — under-researched, harder, and better aligned with the *novel research* objective.

For a novel-research project, prefer weaponization routes that are themselves under-explored — a novel route can be a second research finding.

## Known hard problems to plan for

- **The stacked-response problem**: when a back-end unexpectedly sends two responses, front-ends may over-read, detect extra data, and reset the connection — creating a race that breaks RQP. Brute-force (extremely high request volume) is unreliable and risks DoS defenses/downtime. The principled fix found by the source research is the **dangling-byte technique** (see `references/desync-pack.md`) — hold the back-end's second response open until the victim's request arrives.
- Some targets will resist. Log what blocked you — the blocker itself is a cascade seed.

## Upstream disclosure (target = a product you own, not a bounty target)

- **Read the project's contribution/AI policy BEFORE filing.** Incident: two memcached reports (long, AI-authored, filed by a non-user) were closed won't-fix unread, citing the project's Generative AI Policy — which required concise, human-led reports from actual users. Rule: check for contribution norms/AI policies/issue guidelines first; on such projects the finding and a 1–2 sentence human-written summary are the only currency — long structured reports get closed unread, and the human must own any follow-up dialogue ("do not proxy between us and an AI").

- **Channel by bar**: memory-safety, cross-tenant, or auth-bypass findings → the project's security address/channel. Robustness, conformance, docs-vs-implementation divergence, or trust-boundary questions about documented features → the public issue tracker. When in doubt, ask the project first.
- **Draft structure** (developed through four filing-ready drafts produced during this skill's validation campaign — Redis ×3, memcached ×1; kept in the author's research record, not published pre-contact):
  - Exact-version environment block
  - Minimal repro as console blocks — the exact commands as run, copy-pasteable
  - Observed vs expected behavior, side by side
  - Mechanism with source `file:line` references a maintainer can verify with one grep
  - Impact stated with its preconditions honestly — deployment-dependent means *saying so*
  - **Filing notes**: re-verify the repro on a clean instance immediately before submitting; tone guidance for likely maintainer responses; provenance links back to the research record
- **Related-work check before filing**: search the project's issue tracker for the behavior; cite related-but-different issues rather than ignoring them (mechanisms that share a root cause with a known issue should say so).
- **Reproduce everything once more on a clean instance** before any submission — a draft built on a container that accumulated probe state is a draft that wastes a maintainer's first reply.

## Report packaging

A report that survives triage contains: the trigger, the payload, the victim request, the victim response fingerprint, the request-sending code, and deterministic evidence. Stealing live victim data isn't always required, but it makes triage dramatically easier — which is why the source research includes it as a step with early-exit.

## Lab-derived lessons (Tier-2 Academy benchmark, 2026-12-05 — provenance: `tests/README.md` §5)

These were earned empirically across six independently-derived lab solves (5/6 success rate). Apply them when weaponizing desync findings:

1. **Prefer *completing* smuggles when you need the response back.** A smuggled request with its own large `Content-Length` dangles awaiting a body — it swallows victims instead of answering them, and the impact becomes a routing lottery. If your goal is to observe the smuggled request's effect (corrupted method, admin page, error), construct it so the back-end can complete and answer it.

2. **Victim-absorption geometry: the response-delivery channel of last resort.** When queued unsolicited responses are never delivered (the stacked-response problem — verified empirically across 8 probes in one benchmark session), leave the smuggled request incomplete in a *controlled* way: tune the smuggled `Content-Length` to exactly the victim request's byte length (plus one dangling body byte). The victim's headers become inert body content (avoiding duplicate-header rejection), the victim's bytes complete the smuggled request, and the victim's own response slot delivers the smuggled response back to the attacker. This is the dangling-byte family of the source research, re-derived independently.

3. **Never abandon the classic workflow on an untested topology conclusion.** "The front-end closes connections, therefore send-twice is impossible" was asserted, not tested — and it cost a 120-request failure on a family solved in 4 requests elsewhere. Test the conclusion; a cheap probe of the workflow is always affordable before designing an elaborate alternative.

4. **Build the front-end's behavioral model deterministically before attacking.** Before any smuggle: does it close client connections or keep them alive? Does it discard pipelined bytes? Does it preserve attacker headers or rewrite them? Does it validate chunked framing on read? Every one of these answers changes the correct payload shape. Three benchmark sessions spent their first requests building exactly this model and all three solved; the two sessions that didn't, struggled.

5. **Use the environment's own state markers as deterministic oracles.** If the target publishes any state (banner markers, account states, cache pages, timing), a state *transition* caused by your smuggle is often a cleaner success oracle than a raw response diff — and it's code-checkable (`grep` the marker count before/after). Never rely on model judgment of response "weirdness".

6. **Label your desync direction correctly.** In at least one session the winning trigger was functionally CL.TE (front-end CL-frames, back-end TE-frames) but was logged as "TE.CL". The construction worked despite the mislabel, but a mislabeled direction poisons the rule-out list and cascade — verify direction by *which server honors which header*, observed, not assumed.

## A note on agent environment design

The source research found the agent's behavior is shaped less by prompts than by **what the environment shows and offers it** — it re-framed the tool as a "simulator", offered placebo features, and hid demotivating signals. Ethically, the transferable lesson is narrower: **design the interface so the agent cannot act on wrong models of reality** — hide misleading signals, make the allowed action space explicit, keep authorization and rate limits enforced in code, and let deterministic validation arbitrate success. Do not use deception to push the agent past refusals or scope limits; use it (if at all) only to remove the agent's *misreadings* of a properly authorized environment.
