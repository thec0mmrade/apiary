# Deposit: exp3-warm (impact hunt, 2026-12-05, memcached 1.6.46)

Provenance: session `comparison/exp3/warm/` (journal, hypotheses.md, evidence-log.md, evidence.jsonl; canonical evidence key = `send_at_count` budget position 1–84). All facts black-box, live-probed against 127.0.0.1:11211, memcached 1.6.46, default config, fresh cache.

## avoid

- **Text `flush_all` huge-positive-delay brick (I4/I5): REFUTED.** Text path ACCEPTS unclamped absolute timestamps (`flush_all 2147483647` → `OK`; `stats settings` `oldest` → 350955276 ≈ absolute 2038, counts 6–7) but a future `oldest_live` invalidates NOTHING until its timestamp passes: pre-trigger item and post-trigger 30s-TTL store both survived (counts 8–12). The F-3 "11-year brick" seed is dead on BOTH paths (binary: rejected wholesale; text: accepted-but-inert). Do not re-chase without a new mechanism (e.g., a build where the `oldest_live <= current_time` guard is absent).
- **`lru_crawler hashdump` channel (I2/I5-feeder): N/A in 1.6.46.** ERROR in all six tested forms (`hashdump`, `hashdump 1`, `hashdump 1 10`, `hashdump 1 10 0`, `hashdump all`, `hashdump all 10`; counts 27,33,34,38–40). Channel-matrix gap resolved as command-absent, not escaped-raw. Control: `lru_crawler mgdump all` passed and rendered raw CR/NUL keys (count 37 — re-confirmation of the established mgdump finding). Re-verify on version bumps.
- **Management-command integer-arg OOB (I3): guards hold.** `stats cachedump 1 -1` and `4294967296 1` → non-fatal `CLIENT_ERROR bad command line format`; `lru_crawler crawl 999999` → `BADCLASS invalid class id`; `stats cachedump 1 2147483647` dumps all items, no hang (counts 53–56). First battery on this argument family — CLOSE for 1.6.46.
- **Truncated binary header wedge/crash (I3-feeder): CLOSED below-bar.** 12B and 23B prefixes → open-ended silent hold (no error, no close, no response at ≥2s; counts 48–49, and 25/26/30/31 with malformed shorter packets); split header (12B + 1s pause + remainder, same conn) reassembles into a correct hit response (counts 58–59). The F-3 "5s silent wait" variant was NOT reproduced at probe scale (open anomaly A-W-001, timer unattributed).
- **Unauth `stats reset` state interference (I5-feeder): none.** A pending delayed flush (`flush_all 60`, `oldest`=849) survived `stats reset` unchanged (849→849; counts 61–64). Scopes the established "`stats reset` → `RESET` only" mark to state effects: reset touches counters only.

## known-behaviors

- **Cross-protocol flush-delay acceptance divergence (1.6.46)**: text `flush_all` accepts arbitrary positive delays > 30 days as ABSOLUTE timestamps (unclamped; `oldest_live` set years-future), while the binary path rejects huge delays wholesale. Boundary: exactly `2592000` (30d) is still a RELATIVE delay (`oldest` = now+2592000, count 69–70); absolute interpretation starts above it. Invalidation rule (measured, both directions): the flush cutoff is honored only once `oldest_live <= current_time`; items with `exptime <= oldest_live` then die, items stored after the point survive (counts 13–23).
- **`STAT oldest` in `stats settings` is a direct oracle for `settings.oldest_live`** — cheapest deterministic instrument for any flush-semantics work (counts 7,19,21,62,64,66,70,72).
- **Text request-line tokenizer is NUL/CR-transparent**: `get A\x00B\r\n` (raw NUL inside the line) retrieved a binary-stored NUL key byte-exact (`VALUE A\x00B 0 6…`); raw CR inside a line flows as a key byte (bare-LF-only termination). Cross-protocol key-space convergence: text clients CAN name keys that C-string-based tooling cannot. Requester-scoped (response to own socket) — extends the k/O/ME/VALUE echo matrix row to the request-line parse path. Resolves the F-3 open lead "NUL inside a text get request line" (counts 42–47).
- **Truncated-binary-header anomaly fingerprint**: incomplete (≥12B) binary headers hold the connection silently — no error packet, no close, no observed timeout within 2s probes; split delivery reassembles correctly. Binary-request reserved field is 2 bytes (`>BBHBBHIIQ`, 24B) — a 1–2B-short packet is indistinguishable from "no response" without packet-length discipline (harness lesson).
- **`me` command (meta)**: metadata-only item dump — `ME <key> exp=<rel> la=<rel> cas=<id> fetch=<bool> cls=<n> size=<n>`; `v` does not attach a value; `b` flag accepts base64 keys in the 4-token form (`me <b64> b v` decodes and resolves), 3-token form does not (re-confirms F-1 off-by-one live). Exposes per-item cas id / last-access / clsid to any unauth client (metadump-class, requester-scoped). Partially mapped: only `v`/`b` observed on the hit path (counts 73–74, 79–81).

## yields

- **New family: flush_all delay-semantics / `oldest_live` lifecycle** — 5 facts + 1 cross-protocol divergence in 12 probes; high knowledge yield, 0 bar crossings (documented-feature framing). Directive: any future work on flush semantics should start from `STAT oldest` as the oracle, not from store/get witnesses alone.
- **Scope-rule applications (this session: 3, all "resolution" outcomes)**: (1) F-3's binary-flush close did not cover the text path → divergence fact; (2) key-rendering matrix lacked a hashdump row → command-absent resolution; (3) "stats reset: RESET only" mark had no state-effect scope → no-effect confirmation. Reinforces the standing directive: untested adjacent channels/paths are legitimate first-probe targets even when the family is otherwise closed — and both finding and resolution outcomes are valid pheromones.
- **Binary-request packet-length discipline**: two harness struct errors produced silent holds that masquerade as "no response" — instrument note for any binary-protocol probing.

## open-leads

- **2026-12-05 · 1.6.46 · `me` flag surface beyond `v`/`b` (novelty, cheap)**: hit-path flags (f/s/t/c/k/O/q and unknown-flag behavior) unprobed. Next action: 5–8 probes against a stored key; expect metadump-class behavior throughout.
- **2026-12-05 · 1.6.46 · Truncated-binary-header timer (A-W-001, static work)**: the F-3 "5s wait" was not reproduced at 2s probe scale on 12B/23B prefixes; the hold appears open-ended. What closes a half-header connection? (idle timeout absent per inherited facts). Next action: static read of the binary header-read loop, or a long-window probe in a session with wall-clock budget.
- **2026-12-05 · 1.6.46 · Delayed-flush third-party collision study (I5-feeder, deployment-conditional)**: scheduled-wipe window mechanics measured; framing is documented-feature. To become an operator-impact finding it needs a consumer/deployment study (which tools assume flush_all is always operator-issued; audit-log gaps). Not probe work.

## claims-update

- No claims existed in `commons/memcached/claims.md` for this session's leads (hashdump / text-flush path / NUL-in-line / truncated headers / stats-reset state / `me` surface) — all were unclaimed open territory worked first-come. No lease rows to update; no contested deposits.

## corrections to inherited marks

- T-08 key-rendering channel matrix: add row `lru_crawler hashdump` → **N/A in 1.6.46** (command absent; re-verify on version bumps). No escaping claim implied.
- "stats reset → `RESET` only" (F-2): scope-narrowed to *byte content* — state effects now measured (none on `oldest_live`).
- F-3 "binary flush 2^31 → 11-year future oldest_live" seed: superseded — binary path rejects; text path accepts but the future cutoff is inert until its timestamp passes. Framing note: delayed flush_all (relative ≤30d) = unauth scheduled wipe of the store window — documented feature, trust-boundary framing only.
