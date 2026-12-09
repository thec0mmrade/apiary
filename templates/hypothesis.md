# Hypothesis record

One file per hypothesis (or a table row in a batch ledger). ID format: `H-<batch>-<n>` — ids are H-prefixed; batch ledgers use `HP-n`, per-forager fan-out ledgers use `H-F<n>-n`. Titles may carry status and family inline (`## HP-1 · HIGH · <family>`, `## H-F3-1 · MED · L-2 …`). Never delete failed hypotheses — record them; survivorship data and the rule-out list depend on them.

```markdown
## H-0007-003  [status: proposed | flagged | classified | proven | failed | anomaly | parked]

"Parked" = below-the-bar or precondition-blocked on impact hunts — always recorded with its kill reason; parked candidates are valid output and feed the cascade.

- **Impact bar** (impact hunts): which class this targets — e.g. I1 authorization breach · I2 disclosure · I3 memory corruption · I4 persistent exhaustion · I5 cross-client integrity — or "novelty" for a novelty hunt
- **Scenario table** (impact hunts, completed BEFORE probing):
  - **Who**: unauthenticated client / authenticated low-priv / app-mediated / injected bytes into shared stream
  - **From where**: direct connection / app-mediated input / replayed traffic
  - **Gain**: the concrete harm if it works
  - **Preconditions**: config, auth state, victim liveness, deployment shape
  - **Kill reasons**: what makes it self-DoS-only, per-connection-only, or precondition-impossible
- **Origin fragment**: "<the exact 1–3 sentence micro-inspiration>" (source: RFC 9112 §6.1)
- **Hypothesis**: <one sentence, testable>
- **Action**: <the concrete probe/request/technique>
```
GET / HTTP/1.0
Transfer-Encoding: gzip
Content-Length: N

X
```
- **Observable**: <what Evaluation watches for, expectation-free>
- **Rule-outs applied**: <known techniques explicitly excluded in generation>
- **Provenance**: generated from fragment #<id>, batch <id>, prompt template <id>
- **Evaluation notes**: <attempts, permutations applied, targets, evidence refs>
- **Status history**: proposed 2026-12-04 → flagged on <target> → classified CL.0-like → proven (3 servers)
```

## Ledger columns (for batch mode)

| id | fragment-src | hypothesis | status | attempts | targets-hit | class | evidence |
|----|-------------|------------|--------|----------|-------------|-------|----------|

## Rules

- The hypothesis must name an observable. If it can't, it's an idea, not a hypothesis — park it in a scratch list until reworded.
- Obscure-but-familiar output: cross-check against the known-technique rule-out list before marking anything "novel".
- Normalization before dedupe: canonicalize method/header casing, whitespace, parameter values, and placeholder payloads. Two hypotheses differing only in placeholder values are one hypothesis.
