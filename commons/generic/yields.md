# Generic — yield gradient (methodology level)

Which research *approaches* produced results, across all campaign targets.

| Approach | Results | Directive |
|---|---|---|
| Impact-bar hunts (enumerated bars + scenario tables before probing) | Redis F-B-001 (I5), memcached B-1/C-1 (I5); Session D 2026-12-06: 0 crossings, 7 disciplined closes | The only bar-crossing approach. Frame the objective before ideation. An all-close session is a valid outcome when kills are measured/statically-proven, not fatigue. |
| Static survey → differential battery (binary/disassembly before probes) | Session D: resolved an open lead + a commons contradiction with ~11 commands; caught a dead-code handoff branch | High-leverage: disassembly of call sites + a control-first empirical battery settles family questions cheaply. Verify CFG reachability of candidate sites before declaring a second site. |
| Control-first measurement with counter deltas | Session D: refuted the lru_crawler-disable lead by counter deltas after an initial mis-score from curr_items alone | Derive verdicts from specific counter deltas, never aggregate counts alone; intermediate mis-scores must be superseded explicitly in the record. |
| Novelty-bar hunts (novel behaviors) | Redis F-0001/F-0002, robustness class | Valid output, below impact bar — pair with explicit impact framing if bars are the goal. |
| Cross-principal feature surface (telemetry/tracking/admin on unauth single-tenant services) | Redis F-B-001, memcached B-1/B-2/B-3/C-1/C-2 | Highest-yield seam class: cross-principal integrity is usually the reachable bar. |
| Default-enabled feature scrutiny | memcached B-2/C-2, Redis tracking defaults | What the service does without anyone opting in is where third-party impact lives. |
| Docs-vs-code regression seam | Redis multibulk limit (INT_MAX vs documented 1Mi) | Cheap, high-signal conformance findings; feeds upstream reports. |
| First-principles derivation with knowledge suppression | ShellShock rediscovery (goal met, chain auditable) | Proof the loop can derive known-class techniques without recall; requires suppression rules + honest contamination disclosure. |
