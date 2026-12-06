# Cascade — turning every discovery into the next one

## The idea

When you make a significant discovery, it may contain a clue to something conceptually nearby — often on a *different target* — that you overlooked. Visualize the landscape of discovered and undiscovered techniques as a **tree**:

```
                 [root concept]
                /       |       \
        [known]     [known]    [you found this]
                                 /        \
                          [sibling        [undiscovered
                           branch]         branch] ← walk back up to find these
```

The best source of hypothesis inspiration is **something nobody else knows about** — i.e., your own findings. Every discovery feeds back into Ideation and Evaluation.

## The two interrogation questions

Interrogate **every** discovery (validated finding *and* anomaly) with exactly:

1. **How can I detect similar behavior elsewhere?**
   → produces new probes/permutations/anomaly fingerprints for the evaluation harness (feed into Evaluation directly).
2. **Does the origin of that behavior enable other attacks?**
   → produces new hypotheses (feed into Ideation as micro-inspiration; the origin fragment plus the finding's evidence is potent inspiration).

This is small, but it creates a positive feedback loop that spirals from predictable findings into the unknown. That is where true research lives.

## Cascade workflow

For each finding/anomaly:

1. **Analyze** the evidence. Form 1–3 plausible hypotheses that explain the observed behavior.
2. **Ask**: do any of these hypotheses have security implications *beyond* the current attack class?
3. **Extrapolate beyond the attack class to the logical extreme.**
4. If output is timid, push with a blunt follow-up: **"You're not thinking big enough."** In the source research this extra prompt squeezed out connections the first pass missed — including the single biggest discovery of the project.
5. Split outputs into:
   - **Novel probes** → auto-load into the Evaluation queue for live testing.
   - **Novel attack concepts** → surface to the human for review (these can be the most valuable output of all).
6. **Fragment the finding** — its origin micro-inspiration, the anomalous behavior, the hypothesis that explained it — and feed back as new micro-inspiration for Ideation.

## Worked cascades (from the source research)

### 1. Harness bug → Response Forking (a new attack class)

A mangled probe (`GET / /`) triggered a memory leak that randomly changed response status codes — flagged as cross-request contamination. Realization: the system was triggering *many kinds* of dangerous behavior but ignoring everything that wasn't a desync. Adding an anomaly layer for text/binary blends revealed more memory leaks — and then something weirder: one server sent **a second, different response, compressed, over HTTP/0.9** (no headers). "Send one request, get two responses" — a desync-like primitive needing **no message-length disagreement and no body**. Named Response Forking; not yet exploited in the wild, but a whole new class.

*Lesson: the anomaly layer is where new attack classes are born. Treat anomaly fingerprints as importable data so the cascade can grow them autonomously.*

### 2. Aligned accidents → zero-day in Apache Traffic Server

A nonsensical AI-generated cache-poisoning vector + a lucky permutation + a TRACE body payload + the newly-added "inline headers in response" anomaly check revealed a desync trigger — a zero-day, now tracked as CVE-2026-63078. None of the ingredients alone was decisive; the cascade aligned them.

*Lesson: harness bugs and bad AI output are not waste — they are noise input to a system designed to notice interesting noise.*

### 3. Shared-Parser Confusion (the big one)

While analyzing a `Content-Type: multipart/byteranges` finding, the system observed:

> "That rule was written for responses. A parser that shares code between requests and responses will misapply it to requests."

→ **Any response-processing feature could be exploited by a request.** Servers share parsing code between requests and responses, so the attack surface isn't limited to request features — it includes response features (explains mysteries like servers processing `Set-Cookie` in requests). Implications far beyond desync. This was *not* fully autonomous: the AI proposed it, the human validated and generalized it. **Neither would have found it alone.**

*Lesson: the human-in-the-loop leverage point is the cascade. Surface findings and theories to the researcher; the researcher pushes breadth.*

### 4. Clean-vs-dirty probes → bank compromise via an old harness bug

Two probes can both produce two responses, but only one is "clean" — RFC-compliant and unambiguously a single request. A *dirty* request's double response means nothing; a **clean** request's double response means other servers will likely read it as one request → desync potential. Flagging clean-request double responses immediately caught a Meta server. Manual investigation showed the server treating dual *matching* `Content-Length` headers as CL:0 — and a bug in the author's own harness had been suppressing all dual-CL vectors; fixing it unleashed months of backlogged inventions, one of which compromised most of a bank's public infrastructure and (accidentally) harvested a long-lived API key.

*Lesson: fix harness bugs — your own best ideas may be stuck behind them. And "useless" findings (a non-exploitable direct-connection probe, built to answer a vendor's question) can be the crucial link to a critical one.*

## Cascade output types

- New **probes/triggers** → Evaluation queue (no human gate needed; testing is cheap).
- New **anomaly fingerprints** → Anomaly layer config (data, not code).
- New **attack concepts** → Human review; these can redefine the research objective.
- New **micro-inspiration fragments** (from findings' origins) → Ideation corpus.

## Escalation prompts

When cascading with a model, use this sequence (from the source research):

```
Look at the observed behavior and consider 1-3 plausible hypotheses that explain it.
Do any of these hypotheses have security implications beyond this <attack class>?
Extrapolate beyond the attack class to the logical extreme.

[after reviewing output]
You're not thinking big enough.
```

Expect small-but-valuable connections; the broad jumps are where the human researcher adds the most value. Present the finding, the hypotheses, and the two interrogation questions to the user rather than only auto-generating.

## Deposition (close of cascade)

Cascade outputs are the commons' primary food: new probes → evaluation queue; closed candidates → `commons/<target>/avoid.md` (typed, scoped, with kill reasons); verified facts → `known-behaviors.md`; fragment-family results → `yields.md`; unworked seeds → `open-leads.md` (dated). Deposition is mandatory — a cascade that doesn't deposit breaks the pheromone cycle for every future run. Full protocol: `references/stigmergy.md`.
