# NATS — yield gradient (fragment family → results)

| Fragment family | Results | Notes |
|---|---|---|
| Subject-validation / wildcard-token semantics (PUB/HPUB subject field) | **F-1 bar-crossing (I5 protocol-state divergence), 2 sub-behaviors (KB-1, KB-2)** | Richest seam on this target: the server's validation verdict and execution are decoupled. Cascade from here: permission-path sharing, cluster-route propagation of literal-wildcard subjects, JS stream-subject matching. |
| Cross-principal feature surface ($SYS, $JS.EVENT) | 2 clean closes (isolation works, JS unreachable) | Negative knowledge; matches the generic gradient (this seam class produces results — here, verified negatives). |
| Size-prefix integer edges (PUB/HPUB framing) | 0 crossings; 2 silent-close conformance anomalies | Go-bounded; low expected yield on current versions. |
| CONNECT parser edges | 0 crossings; 1 conformance footnote (UTF-8 acceptance) | Depth blocked by control-line limit. |
| Reply-grammar conformance (+OK semantics, silent closes) | 2 anomaly fingerprints (KB-3/KB-5, A-0003) | Cheap to harvest during any battery; feed anomaly layer, not the impact bar. |

Directive: on NATS targets, prioritize **subject-field semantics across publish paths** (PUB, HPUB, JS API subjects, cluster routes) and any *authenticated* variant of the F-1 divergence (permission-vs-execution coupling).
