# Generic — yield gradient (methodology level)

Which research *approaches* produced results, across all campaign targets.

| Approach | Results | Directive |
|---|---|---|
| Impact-bar hunts (enumerated bars + scenario tables before probing) | Redis F-B-001 (I5), memcached B-1/C-1 (I5) | The only bar-crossing approach. Frame the objective before ideation. |
| Novelty-bar hunts (novel behaviors) | Redis F-0001/F-0002, robustness class | Valid output, below impact bar — pair with explicit impact framing if bars are the goal. |
| Cross-principal feature surface (telemetry/tracking/admin on unauth single-tenant services) | Redis F-B-001, memcached B-1/B-2/B-3/C-1/C-2 | Highest-yield seam class: cross-principal integrity is usually the reachable bar. |
| Default-enabled feature scrutiny | memcached B-2/C-2, Redis tracking defaults | What the service does without anyone opting in is where third-party impact lives. |
| Docs-vs-code regression seam | Redis multibulk limit (INT_MAX vs documented 1Mi) | Cheap, high-signal conformance findings; feeds upstream reports. |
| First-principles derivation with knowledge suppression | ShellShock rediscovery (goal met, chain auditable) | Proof the loop can derive known-class techniques without recall; requires suppression rules + honest contamination disclosure. |
