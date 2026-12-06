# Claims ledger — memcached

Lease format: `lead / claimed-by / claimed-at / status / budget`. Statuses: `claimed → in-progress → resolved | refuted | parked | contested`. Leases decay per `references/stigmergy.md`: a claim with no deposit by expiry is stale and re-claimable. Contradictory deposits → status `contested` until evidence-first reconciliation.

| Lead | Claimed by | Claimed at | Status | Budget | Notes |
|---|---|---|---|---|---|
| Meta protocol parsing audit (youngest parser; inter-protocol key/format divergence) | F-1 | 2026-12-05 | resolved | 150 | Gradient 1.5×; own container 11211 |
| Management/monitoring channel flow-through sweep (post-cachedump-discovery scope-rule application: stats detail/sizes/conns + cachedump forged-ITEM deepening) | F-2 | 2026-12-05 | resolved | 150 | Explorer-of-the-gap: channels NOT covered by the narrowed T-08 mark; own container 11212 |
| Unmarked-territory explorer (CAS/expiry/flush semantics, item-size boundaries, connection lifecycle) | F-3 | 2026-12-05 | resolved | 150 | No marks exist in this space; log scoped negative facts; own container 11213 |
