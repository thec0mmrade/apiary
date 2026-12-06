# Memcached — open leads (dated landmarks)

## Active

- **2026-12-07 · 1.6.46 · Quiet-mode `q` doc-consistency check (I5-feeder, docs access required)**
  Black-box map complete (Session E): `mg <hit> q` EMITS `HD`/`VA` (hits never suppressed), while `mg <miss> q`, `ms`-success, `md`-hit are suppressed; `md`/`ma` misses emit `NF`; all CLIENT_ERROR paths emit. Verify against protocol.txt: does the documented quiet semantics actually match "misses/stores suppressed, hits not"? If docs say quiet suppresses all success responses, this is a docs-vs-implementation divergence candidate. Next action: read protocol.txt (no internet in the loopback lab session; needs a docs-access session).
- **2026-12-07 · 1.6.46 · Meta protocol value-path audit (I3/I5)** — narrowed by Session D: token/flag error paths are bounded and mapped. Remaining unworked surface after Session E: meta value streaming under partial writes (`ms` value-read hang with oversize vlen characterized as silent wait — what happens when the client then completes the value?), `me` command surface, binary-protocol value paths (hardened family excepted). Next action: Session-A source fragment sweep of value paths only; measure on the DIRECT path.

## Narrowed / awaiting static work

- **2026-12-06 · 1.6.46 · What `lru_crawler tocrawl N` actually gates (I4)** — differential CLOSED 2026-12-07 (Session E): tocrawl=1 triggered no crawler run in 9–12s windows with 20-item expired tails (`crawler_starts` 6→6, `crawler_reclaimed` 0 both phases; `expired_unfetched` increments show maintainer-driven reaping in both states). What tocrawl gates in 1.6.46 remains black-box-unknown — remaining work is static disassembly of the tocrawl setting consumer (`settings+0xcc`, set at process_lru_crawler_command 0x300de), not probing. Config change reverted+verified (E-NR-082..084).

## Resolved/closed (2026-12-07)
- **2026-12-05 · Response-bundle pinning at scale (I4)** — RESOLVED (Session E): below-bar close with mechanism correction. Pinning is bytes-governed (≈80,000:1 response-byte amplification per command; observable with ~20 unread `mg` on a 1MB-value key), transient (peer window autotuning absorbs within seconds; freed on close), self-connection-scoped, no cross-client RTT effect, no crash. See avoid.md Session E entry. Evidence: E-NR-001..031.
- **2026-12-05 · Opaque-token byte flow-through → proxied-deployment framing risk (I2/I5-feeder)** — carried unchanged; still requires a testable proxied topology (single-tenant loopback lab out of scope).

## Decayed

- **2026-12-05 · Meta young-parser audit (I3/I5) (original broad form)** — superseded 2026-12-06 by the narrowed value-path audit above after the Session D battery mapped the error paths.
