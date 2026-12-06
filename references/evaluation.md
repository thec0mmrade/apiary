# Evaluation — proving and failing hypotheses at scale

## The evaluation primitive is designed first

The evaluation strategy is the most important component of the whole system: it dictates both the **quality** and the **scope** of discoveries. Design it before generating a single hypothesis.

Two failure modes to engineer against:

- **False positives**: at research scale, noise drowns every notable discovery. Validation must be deterministic.
- **Over-specific detection**: if you only detect the outcomes you *expect*, you only discover what you already know — and miss the best discoveries.

## The core primitive: expectation-free differential detection

The pattern from the source research (where it detected HTTP desyncs):

1. Take a **benign probe request that gets a consistent response** on the target (e.g. `GET /` → `200 OK`).
2. Pair it with the **candidate trigger**, sent over a **separate connection** (so the candidate's own response doesn't mask the effect).
3. Observe whether the benign probe's response **changes** in *any* way.

```
GET / HTTP/1.1              →   HTTP/1.1 200 OK        (baseline, consistent)

<candidate trigger>          +   GET / HTTP/1.1         (probe, separate connection)
                             →   HTTP/1.1 405 Method Not Allowed   ← CHANGE = FLAG
```

Why this is powerful: the system has **no expectations about what the contaminated response should look like**. It detects *any* cross-request contamination — including desync classes or behaviors you don't know exist. Generalize this to any domain: find the "unrelated probe whose response should never change" for your attack class, and flag any change.

**Generalization template**: *Find a witness in your target system whose observable behavior is stable and independent of the candidate technique. Run the candidate. Any change in the witness = flag.*

### Follow-up classification

When a flag fires, run a **classification phase** that pairs the novel trigger with payloads in known attack formats, trying to elicit a *third unique response* from the victim:

```
POST / HTTP/1.1

GET / HTTP/777
X: Y
GET / HTTP/1.1              →   HTTP/1.1 505 HTTP Version Not Supported
```

This tells you which flags map to known classes (cheap to triage, feeds weaponization) versus genuinely novel behavior (gold — cascade on it).

## Vector permutations

Some valid techniques only fire **in combination** with other techniques or conditions (e.g. a 0.CL desync trigger only works paired with an early-response trigger). Add a permutation system that progressively applies transformations:

- Set paths to `/`, `/nul`, random paths.
- Vary method casing (`GET`/`get`), header casing, header whitespace (`Expect :\t100-continue`).
- Repeat probes to reduce non-determinism.
- **Escalation over time**: once a vanilla trigger has hit a validation-attempt threshold, apply more permutations; eventually combine it with random other triggers. In the source research this was designed so that "if you run it long enough it will try over a billion unique triggers per website."

**Design note from the source research's biggest regret**: permutation lists and anomaly fingerprints should be **read in from data, not hard-coded**. A data-driven design is what enables later autonomous feedback loops (cascade feeding new permutations/anomaly patterns straight into the harness).

## The anomaly-detection layer

Beyond pass/fail, flag **unusual responses** — evidence of behavior outside the target attack class that might be something new:

- Text/binary blends in a response body (hinted at memory leaks in the source research).
- Double `<HTML>`, inline HTTP headers inside a body (hinted at second responses = a new attack class).
- Randomly varying status codes across repeated identical probes.
- A **clean, RFC-compliant, unambiguous request** producing *two* responses (see `references/desync-pack.md` — clean-vs-dirty probes).

Every anomaly is a cascade seed: log it, add its fingerprint to the anomaly layer as data, and interrogate it (see `references/cascade.md`). Several of the source research's most significant discoveries (Response Forking, a zero-day in Apache Traffic Server, Shared-Parser Confusion) began as anomalies.

## Protocol-run lessons (non-HTTP adaptation — Redis, 2026-12-05; provenance: `tests/tier3-redis/`)

### Adapting the primitive to stateful (non-HTTP) protocols

The primitive is protocol-agnostic; only the witness changes:

- **Witness**: any stable, cheap command/query whose response is byte-predictable (a ping/echo). Establish baseline consistency with N repeats before any candidate.
- **Witness placement — both channels, every candidate**: run the witness on the *same* connection after the candidate (catches parser-state corruption) AND on a *fresh* connection (catches shared/global-state effects). On per-connection-stateful protocols, same-connection-only effects are still a finding class (silent wedges), just a lower-impact one — classify honestly.
- **Impact observables**: stateful servers expose in-band introspection (connection lists, memory counters, stats) — use them as deterministic oracles (`CLIENT INFO`-style fields, `INFO memory` deltas before/during/after). This is often the cleanest evidence for cross-client-integrity and resource claims.
- Byte-level comparison in code throughout; framing errors are findings too (extra/missing bytes, responses without requests).

### Budget, evidence, and control discipline

- **Budget is enforced in code, and counted per command.** Pipelined protocols amortize many commands into one network round — count what the target *executes*, not packets. The harness must refuse the (cap+1)-th send and stop the session itself: two benchmark sessions exceeded a prompt-stated cap and had to self-report the overage; a third session's harness refused the 151st send and stopped cleanly — that is the pattern to copy.
- **Evidence is written immediately (or atomically), never at end-of-run.** A log-at-end harness crashed mid-session and lost ~33 evidence IDs of transcripts; every conclusion from those runs had to be degraded-labeled in the record. The next session's immediate-logging harness made the same failure a non-event.
- **Interleave control runs — don't just run one.** A probe artifact (the harness's own state-changing command executing mid-battery) produced seven apparent positives that had to be formally retracted. An interleaved control would have caught it in-flight instead of after.
- **Config hygiene**: any target configuration change (test users, settings) is logged and reverted before wrap-up; runtime-only changes preferred.
- **Commons deposition at session close** (see `references/stigmergy.md`): closed candidates → `commons/<target>/avoid.md` (typed, falsifiable, kill reason + evidence pointer); verified environment facts → `known-behaviors.md` (version-pinned); proven fragment families → `yields.md` (reinforcement). A session that closes without depositing has broken the pheromone cycle for every future run.

## Harness engineering

- **Authorization before the first request**: only run against targets covered by a bug bounty/VDP, your own lab, or explicit permission. Keep an allowlist of in-scope domains and enforce it in the harness code, not just in prompts.
- **Rate-limit**: stay below ~1 request/second per domain. In the source research: 30,000 sites, 2,000 threads, heavy per-domain rate limits, running 24/7.
- **Persist everything** in a database/SQLite: per-trigger totals of successes and fails, plus raw evidence for every vulnerable trigger/website pair. Dedupe on ingest.
- **Deterministic validation**: the decision "this worked" is made by code checking mechanical criteria — never by a model eyeballing a response. If a step needs judgment, route it to a separate validation step with fresh context that sees only the evidence.
- **Simple beats clever**: the source research kept the architecture deliberately simple (a scanner + SQLite) to avoid burning time on non-research problems.

## Lab-derived lessons (Tier-2 Academy benchmark, 2026-12-05 — provenance: `tests/README.md` §5)

- **State-marker oracles**: when the target publishes any persistent state (HTML state markers, account states, cache pages), a state *transition* caused by the candidate is a cleaner success oracle than raw response diffing — code-checkable as a marker count (baseline: zero occurrences; post-attack: present), reproducible across independent probes. Validated across five independent solves.
- **Model the front-end first, in code**: connection lifecycle (close vs keep-alive), pipelined-byte handling, header preservation/rewriting, and chunked-framing validation are all deterministically measurable with a handful of probes — and every one changes the correct payload shape. Sessions that measured these first solved in 4–61 requests; the session that skipped it burned 120.
- **Retract over-eager flags from the evidence log when raw captures contradict them** — one benchmark session formally retracted a prior session's "GOAL CONDITION" flag after finding the raw capture empty. The evidence log is append-only for *results*, but corrections belong in it too, explicitly.

## Case study to calibrate against (from the source research)

RFC 9112 §6.1 says a server receiving an HTTP/1.0 message with a `Transfer-Encoding` header MUST treat framing as faulty. The obvious technique is HTTP/1.0 + `Transfer-Encoding: chunked` (known). The system also proposed `Transfer-Encoding: gzip` — novel — which caused a CL.0 desync on multiple live sites including a US government website:

```
GET / HTTP/1.1
Host: redacted.gov           →   302 Object Moved

GET / HTTP/1.0
Transfer-Encoding: gzip
Content-Length: N

X
GET / HTTP/1.1               →   405 Method Not Allowed        ← flag

<same trigger>  +  TRACE / HTTP/1.1 body payload
GET / HTTP/1.1               →   501 Not Implemented           ← classification
```

The point: a *normative-sounding but easy-to-overlook* RFC line, fragmented and fed as micro-inspiration, produced a novel trigger that the expectation-free primitive detected automatically.
