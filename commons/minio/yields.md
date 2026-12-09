# YIELDS — minio — yield-weighted corpus seams

Fresh field seeded 2026-12-08. Seams get yield scores as evidence accumulates (0 unknown, then reinforce/decay).

## Initial seam hypotheses (scores start 0, no inheritance)

- `source:cmd/sts-handlers.go` — STS AssumeRole/session-policy enforcement path
- `source:internal/auth` + `internal/config/identity` — service-account credential lifecycle
- `source:cmd/bucket-handlers.go` + `policy` evaluation chain — wildcard policy evaluation
- `source:internal/handler` — presign verification (signature version/method/scope confusion)
- `source:console-api` boundary — console API served on 9001 vs S3 API on 9000; shared parsers?
- `spec:S3 API docs` — docs-vs-code regressions (spec is ground truth)

## Yields recorded 2026-12-08 (session 1)
- svcacct lifecycle / admin-handlers fallbacks: HIGH (2 findings)
- S3 data-plane kind matrix: LOW (consistent enforcement, closed)
- presign replay path: LOW (enforced)
- sts-handlers: LOW post-fix (chaining closed)

## Yields recorded 2026-12-08 (session B)
- svcacct lifecycle / admin-handlers-users.go parameter-branch seams (esp. `r.Form.Get("user")` short-circuits): HIGH again — FIND-3 family enumeration + FIND-2 second surface both live here (now 4 findings total from this seam)
- GetUserInfo / user-management handlers ordering (authz-vs-resolution): LOW for oracles (post-authz everywhere checked; delete masks)
- STS-derived credentials as enumeration actors: MED (temp creds enumerate parent family; STS keys themselves not listed)

## Yields recorded 2026-12-08 (round C, fan-out)
- parentage-fallback family (ParentUser standing in for authz): VERY HIGH — now proven on FOUR handlers (Info/Delete/InfoAccessKey/RevokeTokens) with two I5-class destructive forms (svcacct sibling destroy = FIND-1; parent STS-fleet destroy = FIND-4) and three I2 disclosure forms. Highest-yield seam in the codebase.
- DenyOnly self-check shape (`IsAllowed(..., DenyOnly=true)` on self/family branches): HIGH — FIND-5 (implied-policy family enumeration incl. STS) and the federated extension (KB-16) both live in this shape; A-10's restricted-only close was half the story.
- policy condition-key provenance (getConditionValues): HIGH — FIND-8 (I1) client-overridable server-authoritative condition keys; unprobed variants L-19/L-20/L-21 keep this seam open.
- object-lock write-path vs replication-header gate: HIGH (single probe family, I5 FIND-9).
- console boundary: LOW for findings (clean same-authority proxy, 5 closes) but produced cheap reusable KBs (KB-17..KB-22) — keep at LOW-MED for future rounds.
- presign replay + POST-policy + replication/notification config: LOW (all closed sound).

## Yields recorded 2026-12-08 (round D, federated-identity fan-out)
- policy condition-key provenance (getConditionValues): VERY HIGH — FIND-10 (IAM-layer extension) + FIND-11 (Deny nullification, both vectors) + presigned-URL embedding, all from the same seam; two new I1s and a divergence (FIND-12). The seam is now proven in BOTH the bucket-policy and IAM evaluation layers. Still-open sub-seams: L-22 (session-policy), L-23 (HTTPS-side).
- DenyOnly self-check shape: VERY HIGH — now proven across providers: internal parents (FIND-5) AND federated DN parents (FIND-13, both LDAP list routes), plus the OIDC route live-and-shaped (KB-38/L-25). The `userProvider`-parameterized RevokeTokens fallback also generalized (FIND-14). Every `IsAllowed(..., DenyOnly=true)` call site is a candidate.
- add-service-account mint surface: MED-HIGH — allowed-by-design confirmed for both derived flavors on both internal and LDAP routes (KB-31/KB-39), but the DenyOnly mechanism (admin-handlers-users.go:2960) is the same family shape; the mint-restricted half stays enforced (A-8 parity ×2 sites).
- console mint/proxy sites: MED (upgraded from LOW) — zero bar-crossers but a systemic pattern emerged (L-29: "session-shaped, not session-validated" at mint sites); cheap closes each.
- IAM-mode interactions (LDAPUsersSysType): LOW-MED — KB-26 (internal-user policy inertness) was an environment constraint, not a finding; the federated handlers themselves were the yield.
