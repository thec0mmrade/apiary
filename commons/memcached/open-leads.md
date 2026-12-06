# Memcached — open leads (dated landmarks)

## Active

- **2026-12-06 · 1.6.46 · What `lru_crawler tocrawl N` actually gates (I4)**
  Measured anomaly: with `tocrawl=1`, an expired item was reaped within 6s but `crawler_reclaimed` did NOT increment and `lru_crawler_running` stayed 0 — the removal was maintainer-driven, not a crawler run. What code path does tocrawl activate in 1.6.46, and can it ever trigger crawler runs? Next action: disassemble the tocrawl setting consumer (`settings+0xcc`, set at process_lru_crawler_command 0x300de) and trace readers; then differential battery tocrawl=0/1 with `crawler_runs`-class counters.
- **2026-12-06 · 1.6.46 · Opaque-token byte flow-through → proxied-deployment framing risk (trust-boundary, I2/I5-feeder)**
  `O` flag token echoes verbatim into meta response headers incl. bare CR (`EN Oa\rv\r\n`). Self-conn only in the direct-client lab; matters only where a proxy/multiplexer mediates meta responses between principals. Out of scope for the loopback single-tenant lab. Next action: only if a proxied topology becomes testable.
- **2026-12-05 · 1.6.46 · Response-bundle pinning at scale (I4)** — carried; **budget-infeasible under a 150-command cap** (needs ≳2000 unread commands/conn; Session D note 2026-12-06). Next action: session with higher cap or multi-connection design; measure `response_obj_bytes`.
- **2026-12-05 · 1.6.46 · Meta protocol value-path audit (I3/I5)** — narrowed by Session D: token/flag error paths are bounded and mapped (see known-behaviors error-path semantics). Remaining unworked surface: meta value streaming (`ms`/`mg` value paths, `ma`/`md` state machine), quiet-mode (`q`) error-queueing semantics, and inter-protocol key/format divergence for *stored value bytes* (not keys). Next action: Session-A source fragment sweep of value paths only.

## Resolved/closed (2026-12-06)
- **Side-thread socket-ownership survey (I5)** — RESOLVED: `watch` is the only live handoff site; metadump/mgdump handoff branch is dead code (no CFG edge). See avoid.md + known-behaviors.
- **`lru_crawler disable` cross-client consequence (I4/I5)** — REFUTED: maintainer reaps expired items independently of the crawler; no expirator death. See avoid.md.

## Decayed

- **2026-12-05 · Meta young-parser audit (I3/I5) (original broad form)** — superseded 2026-12-06 by the narrowed value-path audit above after the Session D battery mapped the error paths.
