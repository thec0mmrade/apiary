# CLAIMS — forgejo — fan-out round 1 (2026-12-08)

One lease per forager. A forager claims before probing. The orchestrator verifies leases at merge. Statuses: `claimed → in-progress → resolved | refuted | parked | contested`.

## Round 1 leases (at launch)

| forager | lead(s) leased | surface family (disjoint) | status | budget sub-cap | brief |
|---------|----------------|---------------------------|--------|----------------|-------|
| F-1 | token lifecycle + permission descent: PAT scope enforcement vs UI authority; org/team membership resolution order; admin-API vs user-API privilege edges; parentage-fallback sweep (any handler deriving a parent's authority from a child credential) on List/Info/Delete-class handlers | management plane · `/api/v1` admin+user identity handlers, org/team/repo-collaborator endpoints | claimed | 30 | /home/c0mmrade/Projects/Forgejo_Research/foragers/F-1/brief.md |
| F-2 | web↔API boundary: session-cookie vs token authority on every route family; attachment/avatar/markup/raw endpoints; CSRF on state-changing web routes; single-port router sanity (API route on web paths, web route on API paths) | web+API boundary · cookie/token equivalence, CSRF, router dispatch | claimed | 30 | /home/c0mmrade/Projects/Forgejo_Research/foragers/F-2/brief.md |
| F-3 | git data plane: git HTTP smart-protocol authz per ref/branch; LFS authz; raw/archive/blame/blob endpoints; path handling (traversal, encoding, case); submodule and mirror edges | git data plane · `/*.git/info+objects`, `/raw/`, `/archive/`, `/blame/`, `/media/` (LFS), file-serving handlers | claimed | 30 | /home/c0mmrade/Projects/Forgejo_Research/foragers/F-3/brief.md |
| F-4 (EXPLORER) | unmarked territory adjacent to F-1..F-3: Actions (workflow runs, artifact/log access across repos), packages/container registry, pull-review/comment boundaries, org-level settings endpoints | explorer lane · coverage BETWEEN marks; scoped negative facts are deliverables even when clean | claimed | 30 | /home/c0mmrade/Projects/Forgejo_Research/foragers/F-4/brief.md |

## Lane boundaries (disjoint means disjoint)

- **F-1** does NOT probe git smart-protocol/raw/archive endpoints (F-3's), does NOT probe web-session cookie behavior or CSRF (F-2's), does NOT probe Actions/packages/pull-review (F-4's). F-1 may mint/rotate/delete ACCESS TOKENS and org/team/membership objects (management plane), and may use repo API endpoints (issues, repo settings via API) to test token scopes.
- **F-2** does NOT probe git smart protocol or LFS (F-3's), does NOT test token SCOPE logic (may use tokens as alternate authority carriers — that is the lane premise — but scope-narrowing semantics on API routes are F-1's), does NOT touch Actions/packages (F-4's). Port-boundary/router sanity probes capped at ≤8 (single port makes this cheap; do not burn the budget on it).
- **F-3** does NOT probe token lifecycle or org/team management, does NOT probe CSRF/session semantics beyond git-credential-vs-token equivalence on git endpoints, does NOT touch Actions/packages (F-4's). Git probes MUST use `git -c credential.helper=` (avoid.md A-4).
- **F-4** does NOT re-open any surface family above; its job is adjacency: Actions artifacts/logs, packages (esp. container registry authz), pull-review/comment boundaries, org-level settings endpoints. Clean results are deliverables (scoped negative facts).
- All foragers: destructive probes (deleting/modifying shared fixture state) use SELF-MINTED state only (own repos, own tokens, own orgs). The shared fixtures (alice/bob/carol, acme-org, devs/viewers, pubrepo/secretrepo/teamrepo) must remain intact — no deleting shared repos/users/tokens; if you must mutate one, RESTORE it in the same probe sequence and record it in your config-changes log.
- No forager uses `forgeadmin`/admin credentials as an ATTACK principal (avoid.md A-3) — admin creds are for SETUP/RESTORE only (e.g. creating a fixture user), and that usage is logged.
- Cross-forager interference: if your probes depend on shared state (e.g. alice's tokens), assume other foragers also read that state — do not disable/rotate shared credentials. Mint your own.

## Round 1 leases — released at merge (2026-12-09)

| forager | lead(s) leased | status | budget used | result |
|---------|----------------|--------|-------------|--------|
| F-1 | management plane: PAT scope enforcement vs UI authority; org/team descent; admin-API edges; parentage-fallback sweep | **completed 2026-12-09 — released**: 29/30 probes, 1 unspent | 29/30 | 0 proven crossings; 1 flagged I5-candidate parked (FIND-2 divergence, no-op on tested shape); 11 closes (A-6..A-16), 5 KBs (KB-6..10), leads L-1..L-4 |
| F-2 | web↔API boundary: session/token authority; CSRF; attachment/markup/raw; router sanity | **completed 2026-12-09 — released**: 30/30, the 31st REFUSED (teardown deferred → orchestrator cleanup MC-1..3) | 30/30 | 0 crossings; 6 closes (A-17..A-22), 5 KBs (KB-11..15), leads L-5..L-8; 2 anomalies (AN-2/AN-3) |
| F-3 | git data plane: smart-protocol authz, LFS, raw/archive/blame, path handling, mirror/submodule | **completed 2026-12-09 — released**: 30/30, the 31st REFUSED in code (enforcement demonstrated) | 30/30 | 0 crossings; 10 closes (A-23..A-32), 5 KBs (KB-16..20), leads L-9..L-12 |
| F-4 (explorer) | Actions, packages/container, pull-review, org settings | **completed 2026-12-09 — released**: 30/30 exact | 30/30 | **1 bar-crossing (FIND-1 · I5)** re-verified by orchestrator MV-1..5; 9 closes (A-33..A-41), 4 KBs (KB-21..24), leads L-13..L-18 |

Round-1 envelope: **119/120** (29+30+30+30). No cap breach; two foragers demonstrated the refuse-the-(N+1)-th enforcement in code. D0 setup 17 exchanges ledgered separately. Residuals after cleanup: F-3's closed PR #1 on acme-org/teamrepo (created via AGit as carol, closed by F-3; PRs have no user-API delete — residual ledgered in config ledger).

## Round 2 leases (cascade round, 2026-12-09) — fresh envelope 120 probes, sub-caps 30/30/30/30

Lanes stay disjoint; each forager owns the leads mapped to its round-1 surface family. Round-1 state available: F-4's self-minted fixtures (user dave, dave/act-priv + act-pub, PR #1 with carol's persisted APPROVED review id=1) — the FIND-1 cascade reuses them.

| forager | lead(s) leased | surface family (disjoint) | status | budget sub-cap | brief |
|---------|----------------|---------------------------|--------|----------------|-------|
| F-1 | L-1, L-2 (FIND-2's impactful variant: non-includes_all team attach/detach against `repo_admin_change_team_access`), L-4 (write-scope issue control) | management plane · org/team attach-detach policy matrix (SELF-MINTED org/repo/teams — do not mutate acme-org) | claimed | 30 | /home/c0mmrade/Projects/Forgejo_Research/foragers/F-1/brief-r2.md |
| F-2 | L-15 (org settings WEB pages, session-cookie path), L-7 (CSRF exempt set live), L-8 residuals (percent-encoding/`..`/matrix router sanity) | web boundary · session-carrying web routes, CSRF exempt set, router deformations | claimed | 30 | /home/c0mmrade/Projects/Forgejo_Research/foragers/F-2/brief-r2.md |
| F-3 | L-9 (AGit `refs/for` against PROTECTED target branches — protected-branch granularity), L-11 (LFS locks/verify live), L-12 (public-only token receive-pack) | git data plane · protected-branch interplay, LFS residual endpoints, scope-token public/private branch | claimed (self-report at completion; released at merge) | 30 | /home/c0mmrade/Projects/Forgejo_Research/foragers/F-3/brief-r2.md |
| F-4 (explorer) | **L-13 (FIND-1 cascade: does a read-only approval satisfy branch-protection required-approvals and unblock merge?)**, L-18 (container PUSH path), L-14 (packages private-owner dynamic) | explorer · pull-review × branch-protection interplay (completes FIND-1), package/container push + private-owner edges | claimed | 30 | /home/c0mmrade/Projects/Forgejo_Research/foragers/F-4/brief-r2.md |

## Round 2 lease boundaries

- F-1 mints its OWN org/repo/teams/members for the policy matrix; acme-org and the shared repos are READ-ONLY for everyone this round. Restore anything you toggle (org policy flags, team configs) and re-verify.
- F-2 does not probe git smart protocol, token scope logic, Actions, packages, or branch protection.
- F-3 uses SELF-MINTED repos for branch-protection config (never add protection to shared fixtures); LFS probes on self-minted repos only.
- F-4 owns the branch-protection × pull-review cascade on dave/act-priv (its own round-1 fixture) + package/container push probes on self-minted state; does not touch F-2's web-session lanes or F-3's git-transport lanes (branch protection API setup is allowed — it is configuration, not transport).
- All: admin creds setup-only; destructive/mutating probes on self-minted state only; restore + re-verify everything touched; ≤1 req/s; heartbeat canon unchanged; refuse the 31st.

## Round 2 leases — released at merge (2026-12-09)

Location-defect note (stigmergy §4): F-2 and F-3 self-reported into this file during round 2 (foragers don't edit commons). Content folded below verbatim; the defect is recorded in the journal and does not change the evidence.

| forager | lead(s) leased | status | budget used | result |
|---------|----------------|--------|-------------|--------|
| F-1 | L-1, L-2 (FIND-2 impactful variant), L-4 | **completed 2026-12-09 — released**: 30/30 exact, 31st refused in code | 30/30 | **2 proven I5 crossings (FIND-3 detach-revocation, FIND-4 attach-grant)**, early-exit ×2 triggered; L-1/L-2/L-4 resolved; AV-F1-12/13 + KB-F1-6..8 (→ A-53/54, KB-25..27); leads L-27..L-30; restoration DB-verified |
| F-2 | L-15, L-7, L-8 | **completed 2026-12-09 — released**: 30/30 | 30/30 | 0 crossings; 3 closes (A-42..44); 2 KBs (KB-28/29); leads L-19/20; anomalies AN-6 (instrument-only); round-1 leftover AN-2 confirmed resolved |
| F-3 | L-9, L-11, L-12 | **completed 2026-12-09 — released**: 26/30 wire (CORRECTION-3 audit; 31st never attempted) | 26/30 | 0 crossings; 5 closes (A-45..49); 4 KBs (KB-30..33); L-9/L-11/L-12 closed, merge-side residual L-21 → F-4 lane; anomaly AN-7 (miscount, corrected per round-1 law) |
| F-4 (explorer) | L-13 (FIND-1 cascade), L-18, L-14 | **completed 2026-12-09 — released**: 26/30 exact, 4 unused | 26/30 | **FIND-1 verdict: gate-inflation-only** (L-13 closed, merge-path compromise refuted — official=0 approval makes no difference to the gate); container PUSH clean (A-50); packages private-owner live-proven (A-51); KB-34..37; new leads L-23..26 |

Round-2 envelope: **112/120** (30+30+26+26). Zero overages. Merge-verification ops ledgered separately (MV-R2-001..042 + teardown; MV-R2-001..017 superseded as invalid-fixture-shape — see findings_batch2.md).

