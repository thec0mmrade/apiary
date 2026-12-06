# Generic — open leads (cross-target seeds)

## Active

- **2026-12-05 · any TCP server · side-thread client-socket ownership survey (I5)**
  Family question from the memcached logger finding: which servers hand live client sockets to non-owner threads (monitoring/logging/export/admin features)? Survey `event_del`-equivalent + hand-off patterns per target *before* probing. Proven: the single richest seam class in the campaign. **Memcached instance resolved 2026-12-06 (1.6.46 default build): `watch` is the only live site; metadump/mgdump handoff branch = dead code (no CFG edge).** Generalization value: memcached's dead-code handoff shows static call-site surveys must verify CFG reachability AND conn survival empirically before declaring a second site.
- **2026-12-05 · any service · default-enabled feature inventory as first recon step**
  Campaign pattern: default-enabled cross-principal features (memcached watch/metadump/crawler, Redis tracking defaults) produced the most impactful findings. Next action: make the inventory a standard Session-A deliverable.

## Decayed

(none yet)
