# Memcached — open leads (dated landmarks)

## Active

- **2026-12-05 · 1.6.46 · Side-thread socket-ownership survey (I5)**
  The `watch` → logger-thread handoff is one instance of a family: which commands cause `event_del` + side-thread ownership of a client socket? Survey `event_del(` call sites across proto_text.c/proto_meta.c/logger.c/crawler.c for other hand-off paths. Next action: source survey, then differential battery per site.
- **2026-12-05 · 1.6.46 · Response-bundle pinning at scale (I4)**
  0 bytes pinned at 20–30 unread commands; the 196:1 claim needs ≳2000 unread commands/conn. Next action: 2500-command pipelined unread run, measure `response_obj_bytes` (rate-limit friendly: single connection, one fill).
- **2026-12-05 · 1.6.46 · `lru_crawler disable` cross-client consequence (I4/I5)**
  Persistent background-expirator death affects all clients (expired items never reclaimed → memory exhaustion drift). Characterize as third-party persistence analog of C-2. Precondition: unauth (documented command). Next action: disable → fill past limit → measure other-client behavior over time.
- **2026-12-05 · 1.6.46 · Meta protocol young-parser audit (I3/I5)**
  Meta (2019, recommended for new clients) is the least-audited parser; only ms/set stream geometry mapped so far. Next action: Session-A style fragment sweep of `proto_parser.c` meta paths with the three-parser confusion question (inter-protocol key/format divergence).

## Decayed

(none yet)
