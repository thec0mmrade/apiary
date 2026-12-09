# CLAIMS — minio — fan-out round C (2026-12-08)

One lease per forager. A forager claims before probing. The orchestrator verifies leases at merge.

| forager | lead(s) leased | surface family (disjoint) | status | budget sub-cap | brief |
|---------|----------------|---------------------------|--------|----------------|-------|
| F-1 | L-9, L-10, L-8 + svcacct-fallback sweep (InfoAccessKey, AddServiceAccount, SetUser/GroupStatus, policy-mapping, RevokeTokens, ExportIAM ordering audit) | management plane · identity-descendancy · admin-handlers-users.go + admin-handlers-idp-*.go (port 9000, admin API) | **completed 2026-12-08 — released**: 29/45 probes; 4 bar-crossers (FIND-4/5/6/7) + L-8/L-9/L-10 resolved | 45 | foragers/F-1/brief.md |
| F-2 | L-3, L-1 (management-plane binding semantics via console), web-identity flows | console/web boundary · port 9001 router + console-originated calls | **completed 2026-12-08 — released**: 41/45 probes; 0 bar-crossers; 5 closes (L-1, L-3, A-13..A-17) | 45 | foragers/F-2/brief.md |
| F-3 | L-2, L-4 + POST-policy condition keys, versioning/retention/object-lock, replication/notification targets | S3 data-plane edges · port 9000, S3 handlers | **completed 2026-12-08 — released**: 30/30 probes (+1 restore); 2 bar-crossers (FIND-8/9) + 3 closes (L-2, L-4-half, A-18..A-20) | 30 | foragers/F-3/brief.md |

Lease boundaries: F-1 does not probe 9001 or S3 object operations; F-2 does not sign admin API requests on 9000 (port-boundary sanity capped at ≤6 probes); F-3 does not touch 9001 or admin identity handlers (root used only for f3- setup).

## Round D (federated-identity fan-out, 2026-12-08)

Mode-window schedule: **F-2 + F-3 run CONCURRENTLY in no-LDAP XL mode; F-1 runs ALONE afterwards in LDAP-on XL mode** (orchestrator flips the server between windows; the idp admin routes only resolve meaningfully with LDAP on, and internal users' policies only resolve with LDAP off — see journal config ledger + KB-26).

| forager | lead(s) leased | surface family (disjoint) | status | budget sub-cap | brief |
|---------|----------------|---------------------------|--------|----------------|-------|
| F-1 | L-14, L-11, DN-parent variants of FIND-5/FIND-6 shapes (KB-13/KB-12 with ParentUser=DN), OIDC bulk sibling (code-only unless Dex stood up) | federated enumeration/revocation · admin-handlers-idp-ldap.go (+idp-openid code-only) — LDAP-on window, port 9000, admin API | claimed | 40 | foragers/F-1/brief.md |
| F-2 | L-19, L-20, L-21, L-18 | S3/IAM condition-key injection + bucket-policy vs signed-user docs-vs-behavior — no-LDAP window, port 9000, S3 data plane + policy setup | claimed | 40 | foragers/F-2/brief.md |
| F-3 | L-13, L-12, L-15, L-16 | identity-descendancy residuals (INTERNAL family) + console/web boundary — no-LDAP window, ports 9000 (admin identity handlers) + 9001 | claimed | 35 | foragers/F-3/brief.md |

Lease boundaries (round D): F-1 does not probe 9001, S3 object ops, or the condition-key/bucket-policy surface (F-2's); F-2 does not sign admin identity handlers or mint service accounts (STS-only minting for its own twins; mc admin policy create/attach for SETUP only); F-3 does not probe bucket-policy conditions (F-2's), does not use the LDAP fleet (ld*-sts/ld*-svc are F-1's), and its destructive probes use SELF-MINTED keys only. F-2 must NOT hold/depend on the shared fleet keys (alice-svc, alice-svc-r, alice-sts, alice-sts-r); F-3 must not delete or disable those shared keys (status disable/enable restore only, on self-minted keys).

## Round D leases — released at merge (2026-12-08)

| forager | lead(s) leased | status | budget used | result |
|---------|----------------|--------|-------------|--------|
| F-1 | L-14, L-11 (destructive), DN-parent FIND-5/FIND-6 variants, L-13 (LDAP), OIDC code-only | **completed 2026-12-08 — released**: 31/40 probes | 31/40 | 3 bar-crossers (FIND-13/14/15); L-14/L-11/L-13(LDAP)/L-8(LDAP half) resolved; A-21..24, KB-35..39; L-25..27 new |
| F-2 | L-19, L-20, L-21, L-18 | **completed 2026-12-08 — released**: 39/40 probes | 39/40 | 3 bar-crossers (FIND-10/11/12); L-21 refuted-protective (A-25); KB-27..30; L-22..24 new; FIND-8 reinforced ×3 |
| F-3 | L-13 (internal), L-12, L-15, L-16 | **completed 2026-12-08 — released**: 37 probes vs cap 35 (**overage +2, self-reported, AN-8**) | 37/35 | 0 bar-crossers, 4 below-bar closes (A-26..29); KB-31..34; L-28..30 new |

Round-D envelope: 107/120 (F-1 31 + F-2 39 + F-3 37). No cap breach except F-3's self-reported +2, recorded as AN-8 with a full per-request accounting table.
