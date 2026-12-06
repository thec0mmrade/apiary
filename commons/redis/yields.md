# Redis — yield gradient (fragment-family → finding counts)

Ideation samples corpus regions proportionally to past yield. Counts reflect findings attributable to each fragment family across the 2026-12-05 runs (exploit-hunt Sessions A–C). Reinforcement rule: a finding derived from a family increments its count and notes the specific sub-seam.

| Fragment family (corpus region) | Proven findings | Bar crossings | Notes |
|---|---|---|---|
| CLIENT TRACKING / push delivery (`tracking.c`) | F-B-001 (push injection), forged-invalidate channel | **1 (I5)** | Highest-yield family — `sendTrackingMessage` client re-pointing and the `__redis__:invalidate` channel are dense seams. Reinforced ×2. |
| Bitmap/bitops internals (`t_bitmap`/Roaring paths, `bitopMustObey`) | dormant I4 lead (2^60 span, replay-path guard skip) | 0 (dormant) | Masterv-priv precondition blocks local proof; keep sampling on replay-path changes. |
| Blocking ops (`blocked.c` wake paths) | wake-on-restore observation (argues against I4) | 0 | Family produced a useful negative; yield 0 but not empty — better model of the wake machinery. |
| Replication/PSYNC entry paths | SYNC/PSYNC client-port flip confirmed (documented) | 0 | Documented behavior — rule-out quality, not finding yield. |
| ACL identity transitions (`acl.c`) | 2 closes (T-07, T-10 adjacent) | 0 | Deluser/load paths closed; negative yield. |
| Inline/multibulk framing (`networking.c` parse) | 2 robustness findings (NUL wedge, INT_MAX limit) | 0 (below bar) | High *bug* yield, low *impact* yield — mine for upstream papers, not bars. |

## Gradient directive for next Session A
- Sample `tracking.c` and push-delivery paths at ~3× base rate (bar-crossing seam).
- Sample `t_bitmap`/replay paths at ~2× (dormant lead may cross with new preconditions).
- Sample inline/multibulk framing at ~0.3× — saturated for impact purposes; reserve for conformance checks.
