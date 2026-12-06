# Redis — known behaviors

Target family: redis/redis. Facts verified against 8.12.x (2026-12-05, evidence in `tests/tier3-redis/` and `tests/memcached-hunt/` runs upstream of this commons). Re-verify on major-version change.

## Protocol / parser environment
- RESP2 inline commands are parsed by C-string scan (`strchr('\n')` — networking.c:3278): embedded NUL in an inline command permanently wedges the connection, no error/close. Same NUL-unsafe scan in the multibulk count line (networking.c:3433). Bulk-length line uses NUL-safe `memchr` (:3513). [robustness; upstream drafts filed]
- Multibulk element-count limit is `ll > INT_MAX` (source), not the documented 1Mi — counts to INT_MAX accepted, parser waits for elements; misleading `expected '$'` error on non-element input. argv allocated progressively in capped 1024-slot chunks (`min(multibulklen, 1024)`) — no up-front memory amplification. [conformance; upstream draft filed]
- Unauthenticated clients: multibulk counts >10 rejected when auth is configured; irrelevant when no password is set.
- Bulk arguments are binary-safe (CRLF/NUL round-trip byte-exact); bulk-length and multibulk-count fields are strict (no sign/whitespace/junk tolerance — all documented errors verbatim).
- No cross-connection parser contamination observed in ~200 probes.

## Client/session environment
- `CLIENT ID`s are sequential and guessable; fresh connections get monotonic IDs.
- `CLIENT TRACKING ON REDIRECT <id>` validates only target existence (`enableTracking`, tracking.c:166); invalidation pushes render into any existing client's stream, `CLIENT INFO` on the victim unchanged (`redir=-1`), attacker shows `redir=<victim>`. [F-B-001, I5 proven ×2]
- `PUBLISH __redis__:invalidate <key>` frames are byte-structurally identical to genuine server invalidations.
- `RESTORE` installs OBJ_BITMAP payloads through a strict validation chain (`deserialize_size == len` → `portable_deserialize_safe` → `internal_validate` → `max>>3 < byte_len` → `≤ BITROAR_MAX_BYTES`): 17/17 malformed variants rejected with `-ERR Bad data format`.
- `RESTORE` accepts a bitmap with `byte_len = 2^60−1` from an 8-byte payload at ~zero resident cost; span-aware BITOP-NOT budget guard is the only span check, and it is skipped on AOF/replication replay paths (`bitopMustObey`). [dormant lead — see open-leads.md]
- PUSH frames append at output-buffer end (no mid-reply insertion window; single-writer).
- `pendingKeys` invalidation is enqueued only for `target == server.current_client` and flushed in the same command's afterCommandEx — no cross-client misdelivery window.
- `trackingRememberKeys` has exactly one call site; `tracking` is always `server.current_client` — OPTIN/OPTOUT cross-principal gate misfire impossible by construction.
- ACL DELUSER deauthenticates and closes subscriber clients synchronously (disableTracking + clearClientPubSubState before identity change); ACL LOAD is validate-then-rekey.
- Pub/sub server-table removal paths are symmetric; the `serverAssertWithInfo(de != NULL)` on unsubscribe is unreachable (all storms clean).
- Blocking-wake starvation (wrong-type keys) is victim-opted and reclaimable: type-restore wakes and serves the blocked client.
- RESP2 pubsub allowlist procs have no shared function-pointer aliases (one proc pointer per command name).

## Fingerprint registry
- `varying-status-on-repeat`, `text-binary-blend`, `double-html`, `inline-headers`, `clean-double-response`, `extra-response`, `silent-wedge`, `count-accepted-over-limit` (see run fingerprints.json files for definitions)
