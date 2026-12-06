# Memcached — known behaviors

Target family: memcached/memcached. Facts verified against 1.6.46 (2026-12-05, `tests/memcached-hunt/`).

## Protocol / dispatch
- **Three parsers for the same operations**: Text (classic), Meta (2019, recommended), Binary (deprecated 2019, still parsed). Protocol dispatch is per-connection by first-byte sniff (`0x80` → binary, else text/meta, memcached.c:2348) — **sniff-once**: no mid-stream parser switching is possible on TCP. UDP listener defaults off.
- Response-bundle pinning: ~20–30 unread commands pin **0 bytes** on loopback (sndbuf absorbs; resp objects freed); pinning requires ≳2000 unread commands/conn. Giant `get` rbuf growth ≈1:1, released on close.
- Keys containing `\0`/`\r`: server-side accepted, but every output channel (metadump, base64 echo, `%0D`-style reflection) escapes them — no key-byte flow-through found.

## Threading / connection lifecycle (highest-yield family)
- `watch` hands the connection to the logger thread via `event_del` (`logger.c:849-858` poll loop reads 1 byte per POLLIN and **discards** it; connection never returned to the worker — `logger_thread_close_watcher` comment: "can't presently send a connection back to the worker"). Effects: own commands silently destroyed (pipelined SET → key never exists); watcher receives other principals' log frames as its only output (cross-principal response substitution; frames cannot interleave mid-write — single-writer bipbuf FIFO).
- The crawler thread's analogous read-branch is structurally unreachable dead code (poll registers POLLOUT only; markers survive active metadump ×10).
- `lru_crawler enable` errors with the thread already alive (auto-starts at boot, crawler.c:620) — misleading error; the real cross-client consequence is on the **disable** path (persistent background-expirator death).
- `verbosity 2` and `lru_crawler` pacing are unauth-reachable, instance-global, and persist after the mutating client disconnects (setting persistence borne by third parties).
- `cache_memlimit 8` (8MB floor — MEMLIMIT_TOO_SMALL below) + fill evicts *other connections'* stored keys (measured: victim 900KB key → fresh-conn miss; evictions 0→7; persisted beyond attacker's session).
- `watch` streams other connections' exact key names/sizes/statuses/clsid and victim fd (`cfd=`) to any unauthenticated connection (default-enabled).
- `lru_crawler metadump all` enumerates every item incl. keys/CAS/exptimes/sizes (default-enabled via `dump_enabled`).

## Fingerprint registry
- `silent-wedge` (watch handoff), `log-frame-substitution`, `cross-client-eviction`, `persistent-setting-mutation`, `metadump-without-enabled-crawler` (resolved: auto-start), `logger-eat-and-write-same-fd` (characterized: single-writer FIFO, no interleave)
