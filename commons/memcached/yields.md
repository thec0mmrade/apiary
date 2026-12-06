# Memcached — yield gradient

| Fragment family (corpus region) | Proven findings | Bar crossings | Notes |
|---|---|---|---|
| Logger/watcher thread lifecycle (`logger.c` handoff + poll loop) | B-1 (silent destruction), C-1 (response substitution); Session D: survey answered, no new site | **1 (I5 mechanism)** | The single richest seam — "who owns the client socket after a side command" family is now CLOSED for default-build 1.6.46 (watch = only live site; metadump/mgdump branch dead code). Reinforced ×3 (survey consumed it); gradient decays until a new version or build flag reopens it. |
| Global settings surface (`verbosity`, `cache_memlimit`, crawler pacing) | B-4, C-2 (persistent mutation + third-party eviction); Session D: `lru_crawler disable` premise refuted | 1 (I5 mechanism, measured) | Session D was a negative yield: the "expirator death" lead died on measurement (maintainer reaps independently). Dedupe discipline: `slabs automove` parked without budget (C-2 mechanism). |
| Telemetry/enumeration defaults (`watch` stream, `metadump all`, `dump_enabled`) | B-2, B-3 | 0 (I2 mechanism, trust-boundary framing) | Yield for disclosure findings; framing must be trust-boundary. |
| Response-object / buffer lifecycle (`thread.c`, `memcached.c` resp handling) | B-5 refutation, T-06 refutation | 0 | Negative yield but produced precise measured bounds (0B pinned at 20–30 cmds). Session D: pinning-at-scale remains budget-infeasible at 150 cmds. |
| Binary protocol integers (`proto_bin.c`) | 0 (Talos family hardened) | 0 | Closed by Session A source check; Session D v2 battery: guards hold on field mismatches (error packets / silent closes, no crash). |
| Meta protocol parsing (`proto_parser.c`) | T-09 partial geometry (byte-exact corruptions, self-stream); Session D error-path map | 0 | Session D mapped token/flag error paths exhaustively (no crash, no corruption); produced 3 behavioral facts (close-divergence, silent-close, opaque flow-through). Remaining: value paths (see open-leads). |
| **Error-path semantics (new family, 2026-12-06)** | 3 behavioral facts (A-D-1..3) | 0 | First yield entry: divergent fatal/non-fatal close on identical error string; silent-close (`ms k 0 b`); opaque-token byte flow-through. Family question: which memcached error paths are fatal vs survivable, and is the mapping docs-consistent? |

## Gradient directive for next Session A
- Side-thread socket-ownership family: **decayed** (closed at n=1 for default build; revisit only on version change or new build flags, e.g. proxy/extstore enabled).
- Sample **error-path semantics** ~2× (new family, cheap deterministic oracles: per-probe conn-survival checks).
- Sample **Meta value paths** ~1.5× (last unworked meta surface).
- Sample global-settings persistence ~1× — only with a *mechanism* hypothesis distinct from C-2 (dedupe rule standing).
- Sample response-object lifecycle ~0.5×; requires a >150-command budget for the pinning lead.
