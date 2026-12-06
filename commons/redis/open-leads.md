# Redis — open leads (dated landmarks)

Dated, unworked seeds. Decay rule: a lead unworked across two major target versions, or six months, moves to the decayed section. Deposit format: date, version observed, lead, precondition, next action.

## Active

- **2026-12-05 · redis 8.12.1 · RESTORE bitmap span amplification on replay paths (I4)**
  A `RESTORE`-installed bitmap can declare `byte_len = 2^60−1` from an 8-byte payload at ~zero resident cost. The only span-aware guard (BITOP-NOT budget, 65537-chunk ceiling) is skipped when bitops arrive via AOF/replication replay (`bitopMustObey`). Precondition: master/replication privileges (or AOF write access). Next action: stand up a master/replica pair locally; craft `RESTORE` payload via replication stream; measure BITOP-NOT cost under the skipped guard.
- **2026-12-05 · redis 8.12.1 · CLIENT PAUSE cross-connection timing** (never probed)
  Pause windows are server-global; untested whether WRITE_PAUSE vs ALL creates asymmetric client states exploitable for cross-client timing/queue effects. Next action: 2-connection differential during pause windows.
- **2026-12-05 · redis 8.12.1 · subscriber-push / tracking interleave** (never probed)
  Whether RESP3 push frames can interleave with command replies mid-command on shared connections. Next action: subscriber + pipelined command interleave battery.
- **2026-12-05 · redis 8.12.1 · multibulk boundary sweep 1048576/77/78** (partially done — limit confirmed absent to INT64; sweep not itemized)
  Low priority: conformance only, upstream draft exists.

## Decayed

(none yet)
