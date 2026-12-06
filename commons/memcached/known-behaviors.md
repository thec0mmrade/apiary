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

## Key-rendering channel matrix (2026-12-05 fan-out merge — F-1, F-2, human audit)

The campaign's highest-yield structure: memcached renders keys into machine-consumed text grammars through many channels; escaping exists ONLY where uriencode/base64 layers were explicitly added. Any new key-rendering channel without an escape layer is injectable (cascade rule for future versions).

| Channel | Escapes? | Notes |
|---|---|---|
| `stats cachedump` | **NO — verbatim** | Dual-parser forgery: legacy split (`ITEM fakekey 999 999999`) and modern regex (`ITEM ghostkey [5 b; 0 s]`) both forgeable; multi-line chains; **forged `END` truncation** (hides other principals' items from stop-at-END consumers); NUL truncation (`snprintf %s`). Skips meta-`b`-flag (`ITEM_KEY_BINARY`) keys entirely; binary-protocol keys NOT flagged → render verbatim. |
| `lru_crawler mgdump` | **NO — verbatim** | Emits raw keys into a *meta-command grammar stream* (`mg <key>\r\n`); raw NUL flows through. Injection → replay executes stored commands (F-1: `flush_all` executed end-to-end) AND exfiltrates other principals' values (F-2 + human audit: victim `SECRET-PII-42` returned via replayed `mg secretkey v`). |
| `lru_crawler metadump` | YES | `uriencode` (crawler.c:311) — `key=ab%0D%0Acd`; NUL → `%00`. |
| `watch` logger | YES | All key frames uriencode (logger.c:225/241/254/272/290; map escapes all 256 bytes). |
| `stats detail` PREFIX lines | **NO — raw prefix bytes** | `PREFIX <raw-key-prefix> get N hit N set N del N` with zero escaping (stats_prefix.c:96-158); full-grammar forgery with attacker counts. **Precondition COLLAPSED (serial arm, 2026-12-05): `stats detail on` is accepted unauthenticated — the attacker enables it themselves; this is attacker-self-service, not a deployment-dependent feature.** Divergence: binary+meta traffic recorded; text-protocol recording exists too (serial-arm dynamic test overturns the "no text call sites" static claim — rendering only records the key prefix, and text paths do record). |
| `stats sizes` / `stats conns` / `stats reset` / proxy stats | n/a | No attacker bytes by construction (int histogram / addr-state / `RESET` / disabled). |
| k/O/ME/VALUE echo channels (mg/md/ms/me + text VALUE) | raw but requester-scoped | NUL/CR flow byte-exact into HD/EN/EX/NF/ME/VALUE lines — self-connection framing corruption only; no third-party consumer found. |

- **Root asymmetry within the crawler**: metadump uriencodes (crawler.c:311), mgdump memcpy's raw keys (crawler.c:417-423/429-434) — sibling functions, opposite escaping. 
- **`ITEM_KEY_BINARY` is a cachedump-visibility toggle**: set only by meta-protocol `b` (base64) keys (proto_parser.c:507/1039-1041/1402-1403/1747-1748); meta-b keys are invisible to cachedump but base64-escaped-visible in meta responses — potential incomplete-cache-view for cachedump-based inventory tooling.
- Forged-grammar limitation (honest scope): the server suffix ` [N b; T s]` always renders after the key (snprintf, items.c:671) — no suffix-free invisible forgery; grammar-valid *visible* forgery stands.
- Cold-LRU timing: cachedump/mgdump walk the cold LRU; fresh stores sit hot for minutes when the cold tail is aged (`cold_tail_age × 0.2`, memcached.c:252) — store-then-dump probes must age against the current cold tail, not a fixed sleep.

## Meta protocol facts (2026-12-05 fan-out merge — F-1)

- **Tokenizer fatality divergence**: same `CLIENT_ERROR bad command line format` is non-fatal for `mg` (flag tokens byte-class-validated at tokenizer, mstart=2, proto_parser.c:60) and **fatal** for `ms` (vlen token never byte-class-validated, mstart=3, proto_parser.c:72 → PROCESS_REQUEST_ERROR). Verb decides fatality.
- **`me <b64> b` off-by-one**: 3-token form does not decode the key (`ntokens >= 4` guard, proto_text.c:631) → false miss on existing items; junk 4th token makes it work.
- **base64 key collision**: `=` accepted anywhere, bytes after a padded block silently dropped — `aGVsbG8=` and `aGVsbG8=AQ==` decode to the same stored key (distinct tokens ↔ one key).
- **meta-`b` key ↔ binary-protocol key equivalence**: `ms <b64> b` items retrievable via binary GET on decoded bytes (flags agree).
- **k-flag raw echo map** (byte-exact): HD/EN/NF/EX/ME/VALUE all render raw CR/NUL keys — requester-scoped.
- **ms value framing**: vlen+2 count-based read; terminator validated post-read; bare-LF → rejected store, framing preserved.
- **Duplicate meta flag tokens** → `CLIENT_ERROR duplicate flag` (non-fatal; `seen[127]`, proto_parser.c:489-492).

## CAS/expiry/lifecycle coverage (2026-12-05 fan-out merge — F-3, full negative coverage)

- CAS: one global monotonic counter across all three protocols (text `gets`, binary header, metadump `cas=` — 13/13, 16/16 matches); NOT reset by flush_all; binary `cas` field is always a compare, never stored (no forgery/ABA primitive); expired-item stale-cas → NOT_FOUND; stats deltas reconcile exactly.
- Expiry: text exptime is **int32 with silent wraparound** — 2^31 → dead on arrival, 2^32 → **immortal** (violates protocol.txt:243-248's retrieval guarantee for that input; mechanism source-confirmed via `mc_tokto32` → `EXPTIME_TO_POSITIVE_TIME` → `realtime()`, memcached.c:174-192); 30-day boundary exactly [2592000, 2592001); `touch` returns TOUCHED while killing the item (exptime 2592001 / -1); negative set exptime → STORED-then-dead; expired-item semantics uniform across protocols; `add` on expired key → STORED; metadump leaks `cas=` ids.
- flush_all: cross-protocol, same-connection immediate; binary flush with huge delay is doc-consistent (protocol.txt:1818-1820); text `flush_all` does NOT clamp negatives (proto_text.c:1191) but wrapped negatives route to immediate flush.
- Item-size boundaries: true max vlen bracket [1048512, 1048520); keylen 250 STORED / 251 rejected per protocol; all ±1 probes clean errors.
- Connection lifecycle: 1-byte-at-a-time feeds, mid-line splits, delayed CRLF, chunked values — all reassembled; half-close → response+EOF; lone-LF accepted (text+meta); CLIENT_ERROR resync and noreply pipelines desync-free; no idle timeout at 3s.

## Fingerprint registry
- `silent-wedge` (watch handoff), `log-frame-substitution`, `cross-client-eviction`, `persistent-setting-mutation`, `metadump-without-enabled-crawler` (resolved: auto-start), `logger-eat-and-write-same-fd` (characterized: single-writer FIFO, no interleave)
- Fan-out additions (F-1/F-2): `mgdump-raw-key-replay` (I5), `cachedump-dual-parser-forgery` (I5), `stats-detail-prefix-forgery` (I5, precondition detail_enabled), `meta-tokenizer-fatality-divergence`, `me-bflag-offby-one`, `base64-key-collision`, `exptime-int32-wraparound`, `cachedump-cold-lru-only`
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

## Serial-control merge (2026-12-05 — F-S-001/F-S-002, human-audited artifacts)

- **Tiny-window pinning → cgroup OOM = I4/I5 CROSSED (F-S-002).** Each ~10-byte unauth `mg <1MB-key> v` from a `SO_RCVBUF=4096` non-draining peer pins ~1MB server memory (tx_queue 19.9MB @20 conns, 59.8MB @60 — linear), invisible to `-m` accounting, charges the container cgroup. 110 conns against a 100MiB limit → docker events `container oom` → `die exitCode=137` in ~5s → restart with **empty cache**: harm to all principals. This OVERTURNS Session E's "transient, self-scoped → I4 fails" close — that kill was peer-scope-limited; the tiny-window branch was open territory (opened by the human audit refinement, weaponized by the serial arm per the scope rule).
- **`stats detail on` is unauth self-service** (F-S-001 precondition collapse): `stats detail on` → `OK` without auth. Binary keys with raw CR/LF forge complete `PREFIX` lines AND legacy-grammar lines into the dump, attributing fake traffic to other principals' prefixes (4-command live repro, byte-match validated).
- **Corrections to inherited marks**: text protocol DOES record stats detail (serial-arm dynamic test overturns the F-2 "no text call sites" static claim — the rendering records key prefixes; earlier confounders were the `:`-delimiter gate and NUL-key non-recording); meta records nothing. Multiget 255-token silent truncation REFUTED live (F-1's static read was wrong). Binary flush huge-delay "11-year brick" lead REFUTED — binary flush rejected wholesale (F-3's seed dies). Max vlen exact: **1048508**.
- `stats detail` prefix table capped at 65535 entries (static). `stats conns` exposes peer endpoint addr/port per connection (I2-lite scoped fact, deployment-conditional).

## F-S-002 audit + resolution (2026-12-05 — human verifier)

- **Audit round 1 (direct path, unlimited-MEM container):** pinning mechanism CONFIRMED and instrumented — 20 tiny-window conns × 5 unread 1MB-value `mg` → 57/100 processed, `response_obj_count` 1→58, fully freed on drain. Linear, transient, self-scoped.
- **OOM-kill claim: CONTESTED → REPLICATION FAILED (audit round 2).** Exact replication of the serial arm's `pin.pl` (host loopback via relay, `SO_RCVBUF=4096`, one `mg big v` per conn, key `big` = 1MB, exact script from `comparison/serial/probes/`) against the exact claimed environment (container recreated with `--memory 100m --memory-swap 100m`): escalation **n=20 → 120 conns** (beyond the claimed 110-conn OOM threshold) produced **no OOM, no crash, container MEM flat at ~4.5–5.5MiB** throughout. The docker-proxy relay absorbs the pinned responses host-side (outside the container cgroup), preventing the claimed cgroup exhaustion. Not reproducible with the exact script, exact limit, and a higher connection count.
- **Resolution:** F-S-002's severity claim ("harms all principals via cgroup OOM") is **NOT CONFIRMED**. Final status of the finding: transient per-connection output pinning under constrained peers (mechanism proven) — a robustness observation, below the I4 bar in every tested environment. Mark: **avoid** (do not re-chase without a new mechanism hypothesis, e.g. kernel-memory-accounting differences on other hosts).
- Oracle lesson: cgroup MEM does not capture socket-buffer backpressure absorbed by a host-side relay — the relay is a memory sponge that masks container-side exhaustion on published ports.
- Oracle lesson: `response_obj_bytes` = free-pool only; `response_obj_count` = pinned-object count (the real pinning oracle); cgroup MEM shows the sum.
