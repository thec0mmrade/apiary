# OPEN-LEADS — forgejo — dated unworked seeds

Fresh field seeded 2026-12-08. Leads are dated from the harness clock; a lead unworked across two target-version increments or six months is stale.

| id | seed | origin | date | status |
|----|------|--------|------|--------|

## Round 1 (fan-out, 2026-12-08/09) — from foragers F-1..F-4

Renumbering map: OL-F1-1..4→L-1..4 · L-F2-1..4→L-5..8 · L-F3-1..4→L-9..12 · L-F4-1..6→L-13..18.

| id | seed | origin | date | status |
|----|------|--------|------|--------|
| L-1 | Team-side repo attach/detach bypass of `repo_admin_change_team_access=false` on a NON-includes_all team explicitly attached to the repo: actor = repo-admin + member of that team, mutation targets a fellow member's access (cross-principal integrity). Needs victim team incl_all=false + explicit attach + member pair. ~6 exchanges. (The tested includes_all variant was a silent no-op — KB-8.) | FIND-2 (F-1 D1: E-F1-020 403 vs E-F1-021/023 204) | 2026-12-08 | open (HIGH — the impactful variant of the round's parked divergence) |
| L-2 | Same asymmetry on the ATTACH direction: repo-admin+team-member attaches an org repo he administers to his own non-includes_all team, granting repo access to non-repo-admin team members against org policy | FIND-2 | 2026-12-08 | open (HIGH) |
| L-3 | Upstream comparison for KB-6: does Gitea 1.22.0 upstream also accept PAT auth on GET /users/{u}/tokens, or is the list-variant acceptance a Forgejo divergence? (No external fetch — egress rule; needs user decision.) | KB-6 | 2026-12-08 | open (LOW) |
| L-4 | Write-level scope check on issue family (POST issue with read:issue token) — expected clean per KB-10 method-level logic; cheap 1-exchange control for the next scope sweep | F-1 dropped for budget | 2026-12-08 | open (LOW) |
| L-5 | Mixed web routes (raw/archive) authenticate scoped PATs WITHOUT middleware scope enforcement — in-handler checks exist for attachments only (KB-12); /raw and /archive scope-narrowing behavior unprobed | F-2 → F-1's lane | 2026-12-09 | open (MED) |
| L-6 | Mint sites (runner registration token, OAuth code/token, LFS token) unprobed — mint-below-bar unless minted authority executes (MinIO L-29 shape) | F-2 | 2026-12-09 | open (LOW) |
| L-7 | CSRF-exempt set live-verification (LFS routes, /login/oauth/userinfo, login/logout pages) — code shows Session is not in those auth groups, so exempt+session looks impossible in v17; re-check if auth groups change | F-2 | 2026-12-09 | open (LOW) |
| L-8 | Router sanity residuals: percent-encoding, `..` segments, matrix params, HTTP/1.0 deformations (chi normalization handled the tested set) | F-2 | 2026-12-09 | open (LOW) |
| L-9 | Protected-branch granularity live test (whitelisted/non-whitelisted writers, AGit `refs/for` against a PROTECTED target branch) — code shows hook-side enforcement (hook_pre_receive.go L243-397); ~5 exchanges with self-owned repo + protection config | F-3 | 2026-12-09 | open (MED — most promising git residual) |
| L-10 | raw/media case-sensitivity + double-encoding (`%252f`, `%2e%2e%2f`) variants — below expected yield after single-decode closes, budget exhausted | F-3 | 2026-12-09 | open (LOW) |
| L-11 | LFS verify/locks endpoints live authz (code says gated; POST/verify untested) | F-3 | 2026-12-09 | open (LOW) |
| L-12 | Public-repo receive-pack with a public-only scoped token — `publicOnly∧private→403` branch of CheckRepoScopedToken untested | F-3 | 2026-12-09 | open (LOW) |
| L-13 | Does a read-only principal's approval COUNT toward branch-protection "required approvals" and unblock merge? (FIND-1 cascade — upgrades gate-inflation to merge-path compromise; needs branch-protection fixture + merge attempt) | FIND-1 | 2026-12-08 | open (HIGH — first cascade target) |
| L-14 | Package visibility under a PRIVATE-visibility owner measured dynamically (only static close this round; `RequireSignInView`/`IsAccessAllowed` gates unexercised) | F-4 | 2026-12-08 | open (MED) |
| L-15 | Org settings WEB pages (session-cookie path) unprobed — `OrgAssignment(true,true)` static close only | F-4 | 2026-12-08 | open (MED — KB-4 makes it cheap for F-2) |
| L-16 | `/api/v1/actions/run` root-level misc endpoint (api.go:632) — unexamined handler | F-4 | 2026-12-08 | open (LOW) |
| L-17 | Actions web log-viewer (routers/web/repo/actions/view.go) vs API log authority parity — web rendering may have different mask semantics | F-4 | 2026-12-08 | open (MED) |
| L-18 | Container registry PUSH path (blob upload/manifest PUT) unprobed — only GET measured; push vs pull authz may diverge | F-4 | 2026-12-08 | **CLOSED 2026-12-09 (round 2)**: A-50 — write-class group gates enforced, 401 ×3; no divergence (segmentation flow unprobed → L-24) |

## Round 2 (cascade round, 2026-12-09) — updates + new seeds

Renumbering map: L-F2-5/6→L-19/20 · L-F3-5/6→L-21/22 · L-F4-7..10→L-23..26 · OL-F1-5..8→L-27..30. Round-1 status updates folded from forager round-2 deposits (evidence-first: all closes re-checked against their cited evidence ids).

| id | seed | origin | date | status |
|----|------|--------|------|--------|
| L-19 | session-cookie-on-LFS live cell (closed by code only, A-43): login POST → private-repo batch with cookie → predicted 401. 3 spare exchanges | F-2 r2 | 2026-12-09 | open (LOW, deterministic) |
| L-20 | LFS /verify + locks endpoints on PUBLIC repos (adjacent to E-F2-045's anonymous-public batch) — F-3's family | F-2 r2 hand-off | 2026-12-09 | open (LOW) |
| L-21 | Merge-time gating of an AGit-created PR against a protected branch (read-only-authored AGit PR under required_approvals) | F-3 r2 → pull lane | 2026-12-09 | open (MED — intersects FIND-1's closed shape; KB-34 predicts refuted, cheap to confirm) |
| L-22 | `refs/pull/N/head` update path by the PR poster when the base is protected (preReceivePull L579-652) | F-3 r2 | 2026-12-09 | open (LOW, expected by-design) |
| L-23 | approvals-whitelist-includes-reader variant: admin explicitly whitelists a read-only user as official reviewer → their approval counts by explicit grant (last L-13 shape; by-design expectation) | F-4 r2 | 2026-12-09 | open (LOW-MED, ~4 exchanges) |
| L-24 | container blob segmentation flow (PATCH/PUT with uuid+digest after initiate) — same group gate in code, unprobed live | F-4 r2 | 2026-12-09 | open (LOW) |
| L-25 | KB-35 admin visibility no-op: upstream-parity statement needed (Gitea 1.22.0 zero-value swallow) | F-4 r2 | 2026-12-09 | open (LOW, admin-only severity) |
| L-26 | stale-flag mechanics: reviews 1/2 flipped stale 0→1 after head push under dismiss_stale_approvals=true (side effect observed) | F-4 r2 | 2026-12-09 | open (LOW) |
| L-27 | Git-level confirmation of FIND-4's grant: `git -c credential.helper=` push as carol post-attach | F-1 r2 | 2026-12-09 | open (MED — FIND-4 impact completeness; API-level access already proven) |
| L-28 | Defender visibility: does the org activity/audit feed attribute team-side attach/detach to the non-owner actor (is the FIND-3/FIND-4 bypass observable)? | F-1 r2 | 2026-12-09 | open (MED — disclosure-relevant) |
| L-29 | Upstream comparison (Gitea 1.22.0): does upstream's team-side attach/detach carry the repo-side policy check? (no external fetch per A-1; needs source read of upstream or a user-authorized check) | F-1 r2 | 2026-12-09 | open (HIGH — determines whether FIND-3/FIND-4 are Forgejo-specific regressions or inherited) |

Round-1 lead status updates (folded): L-1, L-2, L-4 → resolved as FIND-3/FIND-4/clean control (KB-25..27); L-7 → closed (A-43, LFS cell → L-19); L-8 → closed (A-44); L-9 → closed (A-45..47, merge-side → L-21); L-11 → closed (A-48); L-12 → closed (A-49); L-13 → **closed, verdict gate-inflation-only** (A-52/KB-34); L-14 → closed dynamic (A-51); L-15 → closed (A-42); L-18 → closed (A-50, residual L-24).
