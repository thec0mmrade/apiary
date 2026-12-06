# NATS — open leads (dated, unworked)

## Active

- **2026-12-05 · O-1 · permission-path coupling of the F-1 divergence (I1)** — On an *authenticated* multi-account NATS instance: does a publish denied by subject permissions execute anyway when the permission check shares the wildcard-subject validation path that emits `-ERR 'Invalid Publish Subject'` while publishing (KB-1)? Test: account with publish-allow on `w.a` only; publish to `w.*`/denied subject; observe delivery. Untestable on open-mode instances. Provenance: F-1 in `comparison/exp4/warm/findings.md`.
- **2026-12-05 · O-2 · literal-wildcard subjects through JetStream (I5)** — With JS enabled: does a message published to literal `w.*` (KB-2) get captured by streams/consumers whose subject filters are wildcard patterns, and stored/replayed with subject `w.*`? Consumer-filter matching semantics on message-subject wildcard tokens untested. Blocked here: JS unreachable from `$G` (KB-7).
- **2026-12-05 · O-3 · cluster-route propagation of literal-wildcard subjects (I5)** — Instance has `cluster: my_cluster` + `xkey` (route port 6222 out of probe scope). If a literal-wildcard message routes between servers, does the receiving server's matching treat `*` as literal or pattern (KB-2 divergence per hop)? Route-port access required.
- **2026-12-05 · O-4 · pre-CONNECT state semantics (I5/I2)** — PUB/PING executed pre-CONNECT (KB-3) with `+OK`-without-verbose (KB-5). Untested: pre-CONNECT SUB registrations (do they receive messages? survive CONNECT?), pre-CONNECT HPUB, verbose/pedantic defaults in the pre-CONNECT state machine. The pre-CONNECT vs CONNECTed reply divergence for identical frames [E-26 vs E-65] suggests separate parse paths — map the state machine before hunting here.
- **2026-12-05 · O-5 · A-0001 origin** — Container observed freshly restarted at session start ("Up 31s", RestartCount 0 — count reset or restart predates inspection). Cause unknown; check container logs at next session start; a spontaneous server restart would itself be an availability-relevant behavior.
- **2026-12-05 · O-6 · queue-group delivery of literal-wildcard messages (I5)** — Do literal-wildcard-subject messages (KB-2) distribute across queue-group members, and does the queue algorithm handle the `*` token? 3–4 probes on any open-mode instance.

## Decayed

(none yet)
