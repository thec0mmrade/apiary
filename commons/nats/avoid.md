# NATS — avoid field (closed paths + kill reasons)

Each entry states the **tested scope**. Untested channels adjacent to a closed family are open territory.

- **Malformed CONNECT JSON (truncated `{`, array, string, 2^63 field value, bool type-confusion)**: silent close, no `-ERR`, server healthy (RestartCount 0). Scope: v2.15.3, single-op probes on fresh connections; deeply-nested JSON NOT tested (blocked by control-line limit ≈4096B — max achievable depth < Go decoder limit; consider chunked CONNECT-line concatenation untested). [E-49..53, 2026-12-05]
- **HPUB size-prefix edges (hdr>total, negative, 2^63, hdr-huge/total-small, total=2^64)**: silent close, no `-ERR`, no crash. Scope: `headers:true`-negotiated verbose clients, single vectors; hdr_size causing partial-consumption-then-reparse combos NOT tested. [E-102..110, 2026-12-05]
- **PUB size-prefix edges (negative, 2^63, 2^64±1, 10^24)**: silent close, no `-ERR`, no crash; parseable oversize (max_payload+1) → proper `-ERR 'Maximum Payload Violation'`. No memory-corruption observable. [E-14..20, 2026-12-05]
- **`$SYS.>` subscription from `$G`**: accepted, zero delivery across triggered cross-client connect/disconnect events. Scope: open-mode single-account instance, no auth config; multi-account/decentralized setups untested. [E-72..74, 2026-12-05]
- **JetStream storage-fill (I4)**: precondition-impossible on this instance — `$JS.API` unresponsive from `$G` (see KB-7). Scope: this instance's config; JS-enabled deployments are open territory. [2026-12-05]
- **Slow-consumer pending growth / SUB-count explosion (I4)**: parked pre-probe — per-connection state, freed at disconnect → transient self-DoS only. Do not re-derive unless persistence evidence appears (e.g. JS durable consumers). [2026-12-05]
- **Connection-table exhaustion (I4)**: parked pre-probe — trivially known-class TCP DoS, no protocol innovation. [2026-12-05]
- **`-ERR` payload-echo channel (I2)**: no echo of attacker bytes beyond input in 20+ observed error paths (all fixed strings). Scope: the error paths listed in KB-9/KB-10 and subject-validation errors; NOT tested: auth-failure error paths (no auth on instance), cluster/route error paths. [2026-12-05]
- **Cross-subject aliasing via message-subject `*` token**: refuted — message `*` token is literal on delivery matching; exact-token subscribers do NOT receive wildcard-subject messages. [E-70..73, 2026-12-05]
- **NUL-byte subject truncation**: `PUB nultest.a\x00ZZZ` → `+OK` but NOT delivered to `nultest.a` (no truncation-into-other-subject effect; message goes to an undeliverable subject). Publisher self-harm only. [E-37, 2026-12-05]
