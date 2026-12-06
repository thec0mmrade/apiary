# Memcached — avoid field

## Evaluation-phase closes (sessions B/C, 2026-12-05)
- **Cross-parser confusion on one connection** (all bars): dead structurally — sniff-once dispatch, no mid-stream switch. Closed at recon.
- **T-02 response-bundle memory accumulation ~196:1** (I4): refuted by measurement — 0 bytes pinned at 20–30 unread commands (loopback sndbuf absorbs); pinning needs ≳2000 unread commands/conn. E-055..E-061.
- **T-06 giant `get` rbuf growth** (I4): ≈1:1 amplification, released on close. E-065.
- **T-08 key byte-class flow-through** (I5-feeder): server accepts `\0`/`\r` keys but every output channel escapes them (`%0D`, `%00`, base64). E-004..006, E-009.
- **T-10 UDP per-datagram parser alternation** (I5): dead at recon — `udpport=0`, no listener (default).
- **Split-log-line partial-write corruption** (I5): unreachable at loopback scale — needs ≈25k queued frames to exceed sndbuf (~2.5MB); ordering preserved regardless. Designed, not probed (budget).
- **I1 auth/SASL paths**: inactive in default config (`auth_enabled_sasl=no`, `auth_enabled_ascii=no`); Talos integer-overflow family (binary set/update + SASL, 2022) hardened — `proto_bin.c:905-917` bounds verified in source.

## Framing notes for future sessions
- `watch` findings (B-1/C-1) are an **undocumented concurrency defect** — upstream-report track (draft exists), not "documented admin abuse"; keep the framing separate from `watch`-as-telemetry (B-2, documented feature).
- Metadump/watch/crawler admin surface is "documented feature, unauth service" — trust-boundary framing only; novelty requires a *mechanism* discovery like the logger-thread handoff.
