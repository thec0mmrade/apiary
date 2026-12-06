# Redis — avoid field (closed paths + kill reasons)

Consumed as inherited rule-outs. Do not re-open without NEW information (target version change, new observable, or a different premise). Each entry: candidate / bar it was chased for / kill reason / evidence pointer.

## Evaluation-phase closes (exploit-hunt sessions B/C, 2026-12-05)
- **T-03 RESTORE Roaring-bitmap malformed parsing** (I3): validation chain rejected all 17 malformed variants (span 2^k edges, truncated arrays, header mismatches) — `-ERR Bad data format` every time. E-B-005..010.
- **T-04 refcount-blind in-place string mutation (kvobj)** (I3/I5): no divergence under victim pipelined GET vs interleaved mutation. E-B-011.
- **T-05 fat-arg querybuf ownership boundary matrix** (I3): bulklen 32767/32768/32769 × trailing bytes × arg position — all safe. E-B-011.
- **T-02 pending-invalidation / postponed-push misdelivery** (I5/I2): window unreachable — pending keys enqueued only for `target == server.current_client`, flushed same-command; no client swap mid-flight. E-C-001..C-016.
- **T-06 OPTIN/OPTOUT gate on wrong client's flags** (I2/I5): single call site; `tracking` always `server.current_client` — cross-principal misfire impossible by construction. E-C-004..008.
- **T-07 identity-switch skipping pubsub-stamp/tracking-flush** (I1/I2): ACL DELUSER kills subscribers synchronously rather than re-homing; ACL LOAD is validate-then-rekey. Source-level close.
- **T-08 pubsub server-table desync assertion** (I3): all removal paths symmetric; assert unreachable (duplicate subscribe, double unsubscribe, two-client interleave — all clean). C-017..C-046.
- **T-09 blocking-wake starvation / blocked-forever leak** (I4/I5): victim-opted (timeout 0) and reclaimable — type-restore wakes and serves. C-054..C-073.
- **T-10 RESP2 pubsub allowlist proc-pointer confusion** (I1): no shared proc-pointer aliases; one proc per command name. Empirical rejections match documented allowlist errors. C-074..C-086.

## Below-the-bar robustness (upstream drafts exist — do not re-chase for impact)
- Inline NUL wedge (own connection silent wedge; per-connection only). Upstream draft 1.
- Multibulk count to INT_MAX (conformance; no amplification — progressive argv). Upstream draft 2.
- Verbatim `expected '$'` strictness, REPLY SKIP semantics, HELLO version strictness: all documented-behavior matches.

## Cross-target methodology aversions (see ../generic/avoid.md)
- Verifier probe-shape artifacts; narrative contamination; log-at-end evidence loss.
