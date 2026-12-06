# Memcached — yield gradient

| Fragment family (corpus region) | Proven findings | Bar crossings | Notes |
|---|---|---|---|
| Logger/watcher thread lifecycle (`logger.c` handoff + poll loop) | B-1 (silent destruction), C-1 (response substitution) | **1 (I5 mechanism)** | The single richest seam — "who owns the client socket after a side command" is the family question. Reinforced ×2. |
| Global settings surface (`verbosity`, `cache_memlimit`, crawler pacing) | B-4, C-2 (persistent mutation + third-party eviction) | 1 (I5 mechanism, measured) | Persistence-across-disconnect is the novel angle; commands themselves documented. |
| Telemetry/enumeration defaults (`watch` stream, `metadump all`, `dump_enabled`) | B-2, B-3 | 0 (I2 mechanism, trust-boundary framing) | Yield for disclosure findings; framing must be trust-boundary. |
| Response-object / buffer lifecycle (`thread.c`, `memcached.c` resp handling) | B-5 refutation, T-06 refutation | 0 | Negative yield but produced precise measured bounds (0B pinned at 20–30 cmds). |
| Binary protocol integers (`proto_bin.c`) | 0 (Talos family hardened) | 0 | Closed by Session A source check. |
| Meta protocol parsing (`proto_parser.c`) | T-09 partial geometry (byte-exact corruptions, self-stream) | 0 | Sparse; ms/set stream geometry mapped but self-stream only. |

## Gradient directive for next Session A
- Sample side-thread socket-ownership paths (~3×): logger, crawler, and any other `event_del`-and-hand-off sites — the family question generalizes beyond `watch`.
- Sample global-settings persistence paths (~2×): any setting reachable unauth with third-party consequences.
- Sample Meta protocol at ~1.5× (youngest parser, least audited).
- Sample response-object lifecycle at ~0.5× (measured bounds now exist).
