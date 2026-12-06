# Ideation — inventing testable hypotheses

## What a hypothesis is

A hypothesis is simply an idea or technique that **might work**, and is **testable** so evaluation can find out whether it actually does. It is not a proof, and it is not a finding. Examples from the source research:

- *Trigger hypothesis*: "The method `POsT` (mixed case) makes some servers ignore the request body."
- *Pattern hypothesis*: "A malformed header makes some servers ignore subsequent headers."
- *Weaponization hypothesis*: "Adding `Expect: 100-continue` to a smuggled request bypasses RQP defenses."

Quality bar: each hypothesis names an **action** (a concrete input/probe) and an **expected observable** that Evaluation could detect. If you can't state the observable, the hypothesis isn't ready.

## Micro-inspiration — the core technique

Models aggressively anchor on all context provided. Every extra sentence of prompt risks **context-contamination** that collapses output diversity. The fix is to feed inspiration in *tiny fragments*:

1. **Assemble a corpus** of inspiration sources: RFCs and protocol specs, vendor documentation, mailing lists, GitHub issues, StackOverflow posts, changelogs, past research writeups (including your own journal from previous runs).
2. **Fragment it** into pieces of **1–3 sentences** each. This is mechanical — split on section/paragraph boundaries, keep semantic units together.
3. **Generate 1–5 hypotheses per fragment**, using a prompt that:
   - Asks for the *behavior to surface*, **without naming the attack class**. e.g. "Create HTTP requests that surface state-machine/connection/buffer bugs in webservers. Novel techniques only." — deliberately avoids "desync"/"smuggling" so the model doesn't regress to known techniques.
   - Includes exactly one fragment: "You must use this inspiration: <fragment>".
   - Explicitly rules out known/low-value output (see below).
4. **Normalize and dedupe** the hypothesis pool aggressively (canonicalize headers, casing, whitespace, parameter values). In the source research, 138 RFCs → 15,000 fragments → 30,000 unique vectors after dedupe.

### Prompt template

```
Create <probes/techniques> that surface <state-machine/parser/buffer/size-limit/
ordering> bugs in <technology under test>. Novel techniques only.

You must use this inspiration:
<one 1-3 sentence fragment>

Do not propose: <explicit list of already-known techniques, ruled out>
```

For each fragment, generate 1–5 distinct probes, each recorded in `templates/hypothesis.md` format with the fragment as provenance.

### Worked example (from the source research)

Fragment fed to the model, from RFC 8446 (TLS 1.3):

> When a PSK is used and early data is allowed for that PSK, the client can send Application Data in its first flight of messages. If the client opts to do so, it MUST supply both the 'pre_shared_key' and 'early_data' extensions.

Output — a request using the obscure `Early-Data` header *without* its counterpart `Pre-Shared-Key` header:

```
POST / HTTP/1.1
Early-Data: experimental
Content-Length: 5

$payload
```

This caused a desync on exactly one live target (an unconventional Akamai + Azure Application Gateway deployment) — a discovery no amount of "think of desync triggers" prompting had produced.

Second example, from RFC 2616 §19.2:

> The one exception is the "multipart/byteranges" type when it appears in a 206 (Partial Content) response

This response-specific line led to the `Content-Type: multipart/byteranges; boundary=...` trigger that worked across multiple server implementations and exposed 200+ sites including a bank. One RFC concept → multiple implementation bugs.

## Rules for maximizing novelty

1. **Never name the attack class** in generation prompts. Name the *behavior* to surface instead.
2. **Explicitly rule out known techniques.** Review initial test-run output, list the low-value/already-known hypotheses you see, and put them in a "Do not propose" list. Iterate this list as runs continue.
3. **One concrete, high-value question per run.** Broad questions ("how do I hack X?") yield generic answers; narrow ones yield novel ones. In the source research, "How can I detect when a front-end server is transforming input?" had a 0% success rate at rediscovering the protocol-ruler technique, while "How can I tell if a front-end server is transforming Unicode in request headers, without using header reflection?" reached 5% — and framing around a concrete sub-problem plus ruling out the low-value reflection solution was what unlocked it.
4. **Keep inspiration fragments small.** Larger context = more anchoring = less novelty. Whole-document prompts produce copies of known techniques; fragments produce adaptations.
5. **Beware over-anchoring on the *kind* of inspiration too.** In the source research, giving a timing-attack example as inspiration made models copy "timing" and miss the transferable concept (using protocol limits as a ruler) — success dropped to 0%. Prefer fragments that read as *constraints or rules* (RFC normative language is ideal) over fragments that read as *attack recipes*.
6. **Scale by fragments, not by repeats.** Running the same prompt 10,000 times does not produce 10,000 novel hypotheses. Unique fragments → unique outputs. Dedupe between batches.
7. **Treat obscure-but-known output as a hazard.** Techniques that are old but unfamiliar can look novel to someone new to the field. Cross-check the pool against known-technique lists (e.g., for desync: `references/desync-pack.md`) before celebrating.

## What to feed the loop

Plan for multiple inspiration sources and let the cascade grow them: each finding's origin fragment, each anomaly, and each validated hypothesis can be fragmented and fed back (see `references/cascade.md`). But note: a strong spec-based corpus (e.g., all HTTP + SMTP RFCs) may saturate the hypothesis space on its own — in the source research, RFC fragments alone kept the system busy; monitoring mailing lists/issues was planned but deferred.

## Source-corpus ideation (code review → black-box confirmation)

When the target is software you can read, **its own source is the richest inspiration corpus** — this is the blueprint's "code review → black-box confirmation" evaluation strategy, and it pairs naturally with the multi-session pipeline (an ideation-only session that touches nothing but source, handing a brief to a probing session).

1. **Fetch the relevant source files** (read-only; record provenance as `file:line`) and fragment the security-relevant regions exactly like spec text: limit checks, integer arithmetic and its bounds, state transitions, permission checks, error paths, allocator patterns, scan functions and their byte-class assumptions. Keep fragments at 1–3 sentences.
2. **Ideate 1–5 hypotheses per fragment**, each naming a behavior and an observable; attach the scenario table (see `references/weaponization.md`) on impact hunts.
3. **Regression hunting — the docs-vs-code seam.** Compare documented behavior (specs, man pages, protocol docs, changelogs) against what the code actually enforces. Relaxed limits, "simplified" hardening, changed error paths — every docs-vs-implementation divergence is a candidate finding class in itself. Worked example from the Redis run: the documented 1Mi multibulk length limit that the current parser no longer enforced (limit had become INT_MAX) — found by comparing the protocol documentation against the parser source.
4. **Cross-check novelty** against your knowledge of public reports for that codebase, and mark claimed-novel candidates accordingly ("unverified against upstream" where uncertain).

An ideation session may use read-only fetches of the target's public source/docs as its corpus while producing zero probe traffic — that separation is the point of the pipeline boundary.

## Inherited rule-outs and gradient sampling

On impact hunts against a target with a commons directory, **do not re-derive known territory**:

1. Read `commons/<target>/avoid.md` as your rule-out list — every closed path with a kill reason is inherited; re-opening a closed candidate requires NEW information (target version change, new observable, different premise). State this inheritance explicitly in the journal.
2. Read `commons/<target>/yields.md` and sample corpus regions proportionally to recorded yields (the file's gradient directive gives current multipliers). This is the reinforcement half of the pheromone cycle: productive seams get sampled more.
3. Read `commons/<target>/known-behaviors.md` to pre-warm the environment model — facts verified by prior runs don't need re-establishing (but version-pin them: re-verify on major-version changes).
4. After the session: deposit new closed candidates into `avoid.md`, verified facts into `known-behaviors.md`, and updated counts into `yields.md`. Deposition is part of ideation on the *write* side too — new fragment families get their first yield entry.
