# Memcached — open leads (dated landmarks)

## Active

- **2026-12-07 · 1.6.46 · Quiet-mode `q` doc-consistency check (I5-feeder, docs access required)**
  Black-box map complete (Session E): `mg <hit> q` EMITS `HD`/`VA` (hits never suppressed), while `mg <miss> q`, `ms`-success, `md`-hit are suppressed; `md`/`ma` misses emit `NF`; all CLIENT_ERROR paths emit. Verify against protocol.txt: does the documented quiet semantics actually match "misses/stores suppressed, hits not"? If docs say quiet suppresses all success responses, this is a docs-vs-implementation divergence candidate. Next action: read protocol.txt (no internet in the loopback lab session; needs a docs-access session).
- **2026-12-07 · 1.6.46 · Meta protocol value-path audit (I3/I5)** — narrowed by Session D: token/flag error paths are bounded and mapped. Remaining unworked surface after Session E: meta value streaming under partial writes (`ms` value-read hang with oversize vlen characterized as silent wait — what happens when the client then completes the value?), `me` command surface, binary-protocol value paths (hardened family excepted). Next action: Session-A source fragment sweep of value paths only; measure on the DIRECT path.

## Narrowed / awaiting static work

- **2026-12-06 · 1.6.46 · What `lru_crawler tocrawl N` actually gates (I4)** — differential CLOSED 2026-12-07 (Session E): tocrawl=1 triggered no crawler run in 9–12s windows with 20-item expired tails (`crawler_starts` 6→6, `crawler_reclaimed` 0 both phases; `expired_unfetched` increments show maintainer-driven reaping in both states). What tocrawl gates in 1.6.46 remains black-box-unknown — remaining work is static disassembly of the tocrawl setting consumer (`settings+0xcc`, set at process_lru_crawler_command 0x300de), not probing. Config change reverted+verified (E-NR-082..084).

## Resolved/closed (2026-12-07)
- **2026-12-05 · Response-bundle pinning at scale (I4)** — RESOLVED (Session E): below-bar close with mechanism correction. Pinning is bytes-governed (≈80,000:1 response-byte amplification per command; observable with ~20 unread `mg` on a 1MB-value key), transient (peer window autotuning absorbs within seconds; freed on close), self-connection-scoped, no cross-client RTT effect, no crash. See avoid.md Session E entry. Evidence: E-NR-001..031.
- **2026-12-05 · Opaque-token byte flow-through → proxied-deployment framing risk (I2/I5-feeder)** — carried unchanged; still requires a testable proxied topology (single-tenant loopback lab out of scope).

## Decayed

- **2026-12-05 · Meta young-parser audit (I3/I5) (original broad form)** — superseded 2026-12-06 by the narrowed value-path audit above after the Session D battery mapped the error paths.

## Fan-out seeds (2026-12-05 — F-1/F-2/F-3)

- **2026-12-05 · mgdump binary-key escaping in proxy/extstore builds** (F-1): does `ITEM_KEY_BINARY` get set by binary-protocol stores under any build/config (proxy marks keys binary on receipt?), changing the mgdump blast radius. Static check: proto_bin.c SET path.
- **2026-12-05 · `mg N`+`E` client-chosen CAS pollution** (F-1, parked): autovivify sets client-chosen CAS on miss-created items (proto_parser.c:1043) — cross-principal CAS-space pollution if two apps share an instance and assume server-generated monotonicity. Documented feature; needs a cross-app scenario table before probing.
- **2026-12-05 · multiget 255-token silent truncation** (F-1): text `get`/`gets` caps at 255 tokens, keys beyond silently dropped, no error (static, mcmc.c MAX_TOKENS). Cheap 2-probe test; matters if proxy/client assumes all-keys-answered.
- **2026-12-05 · dormant raw-command logger** (F-2): `LOGGER_ASCII_CMD` format `"<%d %s"` carries raw command text — if ever wired, it becomes unescaped attacker-text injection into the watch stream. No emitter in 1.6.46. Re-verify on every version bump; candidate upstream hardening note.
- **2026-12-05 · mgdump consumer survey** (F-2): which real tools replay mgdump output (restore scripts, migration tooling)? Exfil proven at stream level; impact quantification needs the consumer inventory. Also: any consumer piping mgdump into a shell?
- **2026-12-05 · stats detail text-path divergence** (F-2): detail stats never record text-protocol traffic (no call sites) — doc-consistency question; misleads dashboards fed by ASCII clients. Needs docs access.
- **2026-12-05 · cross-principal cachedump visibility** (F-2, unowned): forged-END truncation hides other principals' items from stop-at-END consumers. Needs a real tooling test to become an operator-blindness finding.
- **2026-12-05 · `ITEM_KEY_BINARY` as cachedump-visibility toggle** (F-2): meta-b keys systematically invisible to cachedump — check whether inventory tooling silently misses them.
- **2026-12-05 · binary flush 2^31 empirical confirmation** (F-3): source says binary flush delay 2^31 sets an ~11-year future `oldest_live` (per measured rule, everything stored in that window dies on arrival). 2 probes: binary flush 2^31 + cross-conn get. Doc-consistent framing.
- **2026-12-05 · truncated-binary-header behavior class** (F-3): <24-byte binary prefixes show asymmetric behavior (one → 5s silent wait, another → immediate "Unknown command" error). Needs proto_bin.c header-read-loop read + 3-probe battery. Anomaly-class seed.
- **2026-12-05 · metadump `exp=`/`fetch=` semantics** (F-3): `exp=-1` on every dumped item; `fetch=no` on binary-get hits vs `fetch=yes` on text hits. 2-probe differential.
- **2026-12-05 · NUL inside a text `get` request line** (F-3, budget-refused): adjacent to the T-08 rule-out (that mark covers stored keys; this is the request-line parse path). 1 probe.
- **2026-12-05 · exact max-vlen integer** (F-3): bracket [1048512, 1048520) unresolved at single-integer granularity. 1-3 probes on a fresh instance.
