# Memcached — known behaviors

Target family: memcached/memcached. Facts verified against 1.6.46 (2026-12-05, `tests/memcached-hunt/`; 2026-12-06, `comparison/warm/session-D-impact-hunt/`).

## Protocol / dispatch
- **Three parsers for the same operations**: Text (classic), Meta (2019, recommended), Binary (deprecated 2019, still parsed). Protocol dispatch is per-connection by first-byte sniff (`0x80` → binary, else text/meta, memcached.c:2348) — **sniff-once**: no mid-stream parser switching is possible on TCP. UDP listener defaults off. Re-confirmed 2026-12-06: a text `version` witness on a binary-protocol connection is closed by the server (expected under sniff-once; use fresh-connect server-alive checks for binary batteries).
- Response-bundle pinning: **superseded — see the output-path/pinning mechanics section below.** The "0 bytes pinned at 20–30 unread / requires ≳2000" figures were relay-path artifacts (docker-proxy absorbs server output); the mechanism is bytes-governed, not count-governed. Giant `get` rbuf growth ≈1:1, released on close.
- Keys containing `\0`/`\r`: server-side accepted (binary protocol); output-channel behavior is **channel-dependent** — `lru_crawler metadump` URL-escapes them (`key=ab%0D%0Acd`), but `stats cachedump` emits them **verbatim** into the text stream (`ITEM ab\r\ncd [5 b; 0 s]` → the line splits into `ITEM ab` + bare `cd [5 b; 0 s]`, which violates the `ITEM <key> <flags> <bytes>` grammar). Injection into operator/monitoring parsers consuming cachedump output: confirmed 2026-12-05 (comparison/cold F-0001 + human audit). Narrowed from the earlier over-broad claim "every output channel escapes."
- `stats cachedump` walks the **cold LRU only**: freshly stored items (hot) are not dumped until aged into cold. A quick store-then-dump probe returns bare `END` and can falsely suggest absence — age or force before concluding. **Refined 2026-12-06**: this is a *key* rule-out — the meta opaque (`O`) flag token echoes bytes verbatim into the response header: `mg dk1 Oa\rv v` → `EN Oa\rv\r\n` (bare CR flows through byte-exactly; self-conn only).

## Error-path semantics (2026-12-06, Session D)
- **Fatal/non-fatal divergence on the same error string**: `CLIENT_ERROR bad command line format` closes the connection when raised from `ms` value-length parse failures (negative, 2^63, uint64max) and text `set` uint64max vlen — but is NON-fatal (conn survives) for `mg` with no key, TTL/N/flags/CAS overflow, opaque-too-long, unknown flags, oversized keys, 60-token flood.
- **Silent close**: `ms <key> 0 b\r\n` (b flag, vlen 0) closes the connection with NO response (verified 2×, fresh conns; server healthy after).
- Meta overflow tokens (`T999...9`, `N999...9`, `F999...9`, `C-92233...`, `J` overflow) all → clean `CLIENT_ERROR bad token/invalid flag` responses; conn survives.
- Binary protocol: bodylen 0x7FFFFFFF/0xFFFFFFFF → well-formed error packets ("Invalid..."); keylen/bodylen mismatches → error packet or silent close; no allocation blowup, no crash.

## Threading / connection lifecycle (highest-yield family)
- `watch` hands the connection to the logger thread via `event_del` (`logger.c:849-858` poll loop reads 1 byte per POLLIN and **discards** it; connection never returned to the worker — `logger_thread_close_watcher` comment: "can't presently send a connection back to the worker"). Effects: own commands silently destroyed (pipelined SET → key never exists); watcher receives other principals' log frames as its only output (cross-principal response substitution; frames cannot interleave mid-write — single-writer bipbuf FIFO).
- **Survey answer (2026-12-06)**: `watch` is the ONLY live client-socket-ownership handoff site in default-build 1.6.46. The `conn_watch`+`event_del` branch in `process_lru_crawler_command` (0x300a4, metadump/mgdump) is dead code (no CFG edge); `lru_crawler metadump all` / `lru_crawler mgdump all` connections remain fully functional afterward; mgdump output terminator is meta `EN\r\n` (per-key `mg <key>` replay lines).
- Watcher table: fixed 20 slots, mutex-guarded; registration 21+ fails cleanly (WATCHER_FAILED). Watcher poll registers POLLOUT (data pending) or POLLIN (idle, read-discard close detection), **poll timeout = 0 (non-blocking)**; full watcher buffer → skip (`log_watcher_skipped`), never blocks the logger thread.
- The crawler thread's analogous read-branch is structurally unreachable dead code (poll registers POLLOUT only; markers survive active metadump ×10) — **upgraded 2026-12-06: the entire metadump/mgdump handoff branch is dead code**.
- `lru_crawler enable` errors with the thread already alive (auto-starts at boot, crawler.c:620) — misleading error; after `lru_crawler disable`, `enable` succeeds and triggers immediate reclamation of expired items (crawler_reclaimed 0→5 within 4s).
- **Expired-item reclamation is NOT crawler-dependent**: the LRU maintainer thread reaps expired tail items independently, latency-bound — measured reaping with the crawler disabled (expired_unfetched +1, curr_items −1 within 10s). Default config (`lru_crawler_tocrawl=0`) has no periodic crawler-driven reaper (0 crawler_reclaimed in 10s with items expired); `tocrawl N` did not increase crawler_reclaimed in the observed windows — what tocrawl gates in 1.6.46 remains open (see open-leads).
- `verbosity 2` and `lru_crawler` pacing are unauth-reachable, instance-global, and persist after the mutating client disconnects (setting persistence borne by third parties).
- `cache_memlimit 8` (8MB floor — MEMLIMIT_TOO_SMALL below) + fill evicts *other connections'* stored keys (measured: victim 900KB key → fresh-conn miss; evictions 0→7; persisted beyond attacker's session).
- `watch` streams other connections' exact key names/sizes/statuses/clsid and victim fd (`cfd=`) to any unauthenticated connection (default-enabled).
- `lru_crawler metadump all` enumerates every item incl. keys/CAS/exptimes/sizes (default-enabled via `dump_enabled`).

## Fingerprint registry
- `silent-wedge` (watch handoff), `log-frame-substitution`, `cross-client-eviction`, `persistent-setting-mutation`, `metadump-without-enabled-crawler` (resolved: auto-start), `logger-eat-and-write-same-fd` (characterized: single-writer FIFO, no interleave)
- Added 2026-12-06: `close-after-vlen-parse-error` (ms/set vlen parse failures fatal-close; same string non-fatal elsewhere), `silent-close-no-response` (ms b flag vlen 0), `opaque-byte-flow-through` (O token echoes \r verbatim into response header).
- Added 2026-12-05 (Session E): `relay-output-absorption` (docker-proxy absorbs server output; relay-path "0 pinned" claims describe the relay), `relay-splice-stall` (mid-stream delivery stall + ≈400ms/cmd RTT on loopback through relay), `output-block-txqueue-pinning` (direct: tx_queue 2.5MB + obj_count 18 while output exceeds kernel absorption; transient, freed on close), `quiet-hit-responds` (mg hit+q emits HD — quiet suppresses misses/stores only), `ms-oversize-vlen-silent-wait` (vlen > item limit: no error, waits for value bytes), `ms-b-flag-key-decode-error` (ms k 5 b → "error decoding key", diverges from vlen-0-b silent close).

## Output-path / response-pinning mechanics (2026-12-05, Session E — direct path, 1.6.46)
- Pinning is **bytes-governed**: unread response bytes beyond (server sndbuf + peer receive-window absorption) pin server-side. ≈80,000:1 response-byte amplification per command with 1MB-value `mg` — observable with ~20 commands. Growth transient: peer window autotuning absorbs within seconds; everything freed on drain/close. Server input consumption continues while output-blocked (`cmd_get` incremented for all 20 unread commands).
- **Audit refinement (2026-12-05, human verifier — cross-namespace peer):** "input consumption continues" is peer-window-dependent. With a cross-namespace peer whose `SO_RCVBUF` is tiny (4KB, no autotuning), the server consumed **1 of 20** commands (`cmd_get` +1), pinned exactly one response object (~900KB), and **stopped reading input** while its output path was blocked. The loopback peer's autotuning buffers are what allowed deep consumption. Rule: stall depth is a function of the peer's absorption capacity — scope any pinning claim to the peer path used (relay / loopback-in-netns / cross-namespace).
- **Date correction**: deposits in this section were made 2026-12-05 (Session E recorded "2026-12-05" — provenance-date error, corrected by the human verifier).
- **`response_obj_bytes` (global stats) counts the free pool only** — it stayed 65536 while `response_obj_count` went 1→18 with responses queued. Valid oracles for output-blocking: `response_obj_count`, `/proc/net/tcp tx_queue` (container netns), docker MEM, `bytes_written`.
- `stats conns` in 1.6.46 exposes NO per-connection response-queue counters (addr/state/secs_since_last_cmd only).

## Quiet-mode map (2026-12-05, Session E — byte-exact, E-NR-033..053)
| command | outcome | response |
|---|---|---|
| mg <miss> | miss | EN |
| mg <miss> q | miss | suppressed |
| mg <hit> q | hit | **HD (NOT suppressed)** |
| mg <hit> q v | hit | **VA (NOT suppressed)** |
| mg q <unknown flag> | error | CLIENT_ERROR |
| ms <store> q | success | suppressed |
| ms q <overflow token> | error | CLIENT_ERROR |
| md <hit> q | success | suppressed |
| md <miss> q | miss | NF |
| ma <miss> q | miss | NF |
| ma q <non-numeric> | error | CLIENT_ERROR |
- Attribution pipelines: [q-hit,q-hit,mn]→`HD HD MN`; [q-miss,mn]→`MN`. Deterministic per (command,outcome) — no misattribution ambiguity. Doc-consistency of the hit-responds behavior unverified (no docs access) — see open-leads.

## Value fidelity (2026-12-05, Session E)
- Stored values are byte-exact across text (`set`/`get`) and meta (`ms`/`mg v`) paths: 102,400B value containing every byte 0x00–0xFF matched on both read paths; 7B value with NUL/CR/LF matched on both.

## Misc verified (2026-12-05)
- `mn j1 j2` → `MN` (junk tokens tolerated). `mg` with no key → CLIENT_ERROR bad command line format (non-fatal). `md C<overflow>` → CLIENT_ERROR bad token (non-fatal). Text `noreply` still emits parse errors (bad flags line).
