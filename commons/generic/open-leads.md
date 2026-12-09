# Generic — open leads (cross-target seeds)

## Active

- **2026-12-05 · any TCP server · side-thread client-socket ownership survey (I5)**
  Family question from the memcached logger finding: which servers hand live client sockets to non-owner threads (monitoring/logging/export/admin features)? Survey `event_del`-equivalent + hand-off patterns per target *before* probing. Proven: the single richest seam class in the campaign. **Memcached instance resolved 2026-12-06 (1.6.46 default build): `watch` is the only live site; metadump/mgdump handoff branch = dead code (no CFG edge).** Generalization value: memcached's dead-code handoff shows static call-site surveys must verify CFG reachability AND conn survival empirically before declaring a second site.
- **2026-12-05 · any service · default-enabled feature inventory as first recon step**
  Campaign pattern: default-enabled cross-principal features (memcached watch/metadump/crawler, Redis tracking defaults) produced the most impactful findings. Next action: make the inventory a standard Session-A deliverable.

- **2026-12-09 · any multi-principal target · authz-ordering / parentage-fallback survey as first-recon step (I1/I2/I5)**
  Proven the single richest seam across four targets (Redis, memcached, MinIO, Forgejo — see `yields.md`). Before probing, statically enumerate: (a) handlers that resolve an org/user/key/target *before* the authorization call (resolve-then-mask → existence-oracle candidates), and (b) any "self/family" branch where a child credential (scoped token, svcacct/STS, team/org membership, deploy key) derives or acts on the *parent's* authority without a fresh authz check. Make this a standard Session-A deliverable alongside the default-enabled-feature inventory. Generalizes the MinIO `IsAllowed(..., DenyOnly=true)` self-check family and the Forgejo team-side attach/detach bypass (FIND-3/FIND-4).

## Decayed

(none yet)
