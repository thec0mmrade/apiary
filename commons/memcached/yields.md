# Memcached — yield gradient

| Fragment family (corpus region) | Proven findings | Bar crossings | Notes |
|---|---|---|---|
| Logger/watcher thread lifecycle (`logger.c` handoff + poll loop) | B-1 (silent destruction), C-1 (response substitution); Session D: survey answered, no new site | **1 (I5 mechanism)** | The single richest seam — "who owns the client socket after a side command" family is now CLOSED for default-build 1.6.46 (watch = only live site; metadump/mgdump branch dead code). Reinforced ×3 (survey consumed it); gradient decays until a new version or build flag reopens it. |
| Global settings surface (`verbosity`, `cache_memlimit`, crawler pacing) | B-4, C-2 (persistent mutation + third-party eviction); Session D: `lru_crawler disable` premise refuted | 1 (I5 mechanism, measured) | Session D was a negative yield: the "expirator death" lead died on measurement (maintainer reaps independently). Dedupe discipline: `slabs automove` parked without budget (C-2 mechanism). |
| Telemetry/enumeration defaults (`watch` stream, `metadump all`, `dump_enabled`) | B-2, B-3 | 0 (I2 mechanism, trust-boundary framing) | Yield for disclosure findings; framing must be trust-boundary. |
| Response-object / buffer lifecycle (`thread.c`, `memcached.c` resp handling) | B-5 refutation, T-06 refutation; Session E: pinning mechanism mapped (bytes-governed, transient, ~80k:1 amplification) | 0 | **Gradient directive superseded 2026-12-07**: pinning-at-scale is feasible in ~21 commands (value amplification), not >150/2000 — the old budget-infeasibility note was a relay-artifact + command-count framing error. Instrument: direct path + `response_obj_count` + `/proc/net/tcp tx_queue`. `response_obj_bytes` counts only the free pool. |
| Binary protocol integers (`proto_bin.c`) | 0 (Talos family hardened) | 0 | Closed by Session A source check; Session D v2 battery: guards hold on field mismatches (error packets / silent closes, no crash). |
| Meta protocol parsing (`proto_parser.c`) | T-09 partial geometry (byte-exact corruptions, self-stream); Session D error-path map | 0 | Session D mapped token/flag error paths exhaustively (no crash, no corruption); produced 3 behavioral facts (close-divergence, silent-close, opaque flow-through). Remaining: value paths (see open-leads). |
| **Error-path semantics (new family, 2026-12-06)** | 3 behavioral facts (A-D-1..3); Session E: +2 facts (oversize-vlen silent wait; b-flag key-decode error) | 0 | First yield entry: divergent fatal/non-fatal close on identical error string; silent-close (`ms k 0 b`); opaque-token byte flow-through. Family question: which memcached error paths are fatal vs survivable, and is the mapping docs-consistent? Session E additions were response-presence data only (conn-survival instrumentation bug in E — see run record). |
| **Measurement environment / output-path instrumentation (new family, 2026-12-07)** | docker-proxy confounder discovery + direct-path instrument; pinning mechanism mapped | 0 (bar) — high *knowledge* yield | Highest-value family this session: relay absorbs server output + stalls mid-stream + ≈400ms/cmd RTT; invalidates/narrows relay-path marks. Direct instrument: `docker exec <c> bash /dev/tcp` + `/proc/net/tcp tx_queue` + `response_obj_count`. |
| **Quiet-mode semantics (new family, 2026-12-07)** | full suppression map (11 rows) + attribution pipelines | 0 (misattribution closed) | Deterministic per (command,outcome); hits-never-suppressed is the doc-consistency seed. |

## Gradient directive for next Session A
- Side-thread socket-ownership family: **decayed** (closed at n=1 for default build; revisit only on version change or new build flags, e.g. proxy/extstore enabled).
- Sample **error-path semantics** ~2× (cheap deterministic oracles: per-probe conn-survival checks — fix the E-session conn_broken detector bug first: distinguish socket.timeout from EOF).
- Sample **Meta value paths** ~1.5× (last unworked meta surface).
- Sample **quiet-mode/docs-consistency** ~1× — only with docs access (protocol.txt); the black-box map is complete (known-behaviors).
- Sample global-settings persistence ~1× — only with a *mechanism* hypothesis distinct from C-2 (dedupe rule standing).
- Sample response-object lifecycle ~0.5× — **budget note obsolete**: value amplification makes pinning batteries ~21 commands; measure on the DIRECT path only.

## Fan-out gradient update (2026-12-05 — F-1/F-2/F-3 + human audit)
- **Key-rendering channel sweep family: +3 bar-crossing channels** (cachedump dual-parser forgery, mgdump injection+exfil, stats-detail prefix forgery) — now the highest-yield seam in the memcached commons; reinforced ×3 (F-1, F-2, human audit). Directive: any new key-rendering channel without an escape layer is injectable; sweep new channels first.
- **Crawler output escaping asymmetry family (NEW)**: metadump uriencode vs mgdump raw vs cachedump raw — produced a bar crossing on first sampling; reinforced (F-1 + F-2 convergent + audit).
- **Meta protocol parsing family (proto_parser.c/mcmc.c)**: +7 verified facts, 1 bar crossing (mgdump adjacent); token/flag surface exhaustively mapped — **CLOSE family for 1.6.46 default builds**; reopen on version bumps.
- **Error-path semantics family**: +1 source-attributed mechanism (mstart 60-vs-72 fatality divergence); the family question ("which error paths are fatal vs survivable") has its meta answer; value framing closed (F-1.7).
- **CAS/expiry/boundary/lifecycle families**: full negative coverage, zero findings, scoped closes — **CLOSE for 1.6.46** (re-open on version bumps); boundary-lattice bisect and same-connection pipelined control families reinforced as decisive techniques.
- **Parser-internals family (base64/tokenizer)**: +2 (collision, fatality divergence); medium yield.
- Superseded directive: "binary response lifecycle 0.5×" replaced — binary set/get framing is now a *prerequisite* for the key-rendering family (injection storage path).

## Serial-control gradient update (2026-12-05)
- **Tiny-window pinning family: +1 bar crossing (I4/I5, cgroup OOM kill)** — now the highest-severity finding in the memcached commons. Opened by a human-audit refinement, weaponized via the scope rule. Directive: peer-absorption limits (SO_RCVBUF games) are the multiplier for ANY output-pinning claim; measure with a non-draining constrained peer before closing I4.
- **Key-rendering channel family: reinforced again** (stats detail precondition collapse upgraded F-2's finding to unauth self-service) — remains the top seam; the serial arm spent ~1/3 of budget there and crossed.
- **Measurement-path family reinforced**: direct-path + cgroup instrumentation converted two stale marks (pinning persistence; detail precondition). Deposition rule: when a mark closes a lead, ask "what measurement path or peer shape would reopen it?"
