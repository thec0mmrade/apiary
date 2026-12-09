# YIELDS — forgejo — yield-weighted corpus seams

Fresh field seeded 2026-12-08. Seams get yield scores as evidence accumulates (0 unknown, then reinforce/decay). Scores use the fixed vocabulary LOW | MED | HIGH (+qualifiers); the crossings count is the number of I-bar mentions in the entry.

## Initial seam hypotheses (scores start 0, no inheritance)

- `source:permission descent chain` — instance → org → team → repo → unit resolution order (routers/services that load owner/team and check perms)
- `source:token scope enforcement` — scoped PAT `requireScope` middleware vs the UI's own authority
- `source:web↔api boundary` — cookie vs token authority, CSRF, single-port router sanity
- `source:git data plane` — git HTTP smart protocol authz, LFS, raw/archive/blame/blob
- `source:adjacent features` — Actions artifacts/logs, packages/container registry, pull-review/comment boundaries, org settings endpoints

## Yields recorded 2026-12-08/09 (round 1, fan-out)

- pull-review authority family: **HIGH (1 proven I5 crossing — FIND-1)** — route gate `reqRepoReader` + handler self-approval-only + service without authority check; web≡API parity; structural gate-count implications; family still open (L-13 branch-protection cascade).
- repo/team attach-detach policy asymmetry (descent chain): **MED (1 flagged I5-candidate, parked)** — repo-side vs team-side route divergence (FIND-2); impactful variant parked on untested non-includes_all shape (L-1/L-2).
- token scope enforcement (management plane): **LOW** — group-level gates cover all actions families; list-variant auth-method divergence self-only (KB-6); method-level checks consistent (KB-10).
- permission descent (org/team): **LOW-MED** — org-ownership/membership gates hold everywhere tested (A-11/A-12/A-39); divergence sits in the attach-detach policy pair only.
- web↔API auth-family split: **LOW** — airtight both directions (A-17/A-18); Fetch-Metadata CSRF MED watch (KB-11 headerless pass, below bar).
- git smart-protocol authz chain: **LOW** — single choke point, consistently guarded; hook deferral soft seam holds (A-23).
- file-serving families (raw/media/blame/archive): **LOW** — identical middleware, masked 404s (A-26).
- LFS: **MED** — carrier asymmetry (KB-19) + unprobed locks/verify (L-11); 0 crossings.
- AGit/procReceiveRefs: **MED** — designed read-only PR creation (A-24); protected-branch interplay unprobed (L-9).
- Actions API: **LOW** — masked reads + gated writes (A-33..35).
- packages/container: **LOW-MED** — public-owner by-design, scopes enforced; private-owner edge static-only (A-37, L-14, L-18).
- router sanity (path-prefix lane): **LOW** — no cross-middleware spelling found (A-22); percent-encoding residuals parked (L-8).

## Yields recorded 2026-12-09 (round 2, cascade fan-out)

- permission descent chain (org/team attach-detach): **VERY HIGH (2 proven I5 crossings — FIND-3/FIND-4)** — the team-side routes execute real cross-principal mutations with no org-policy check while the sibling repo-side route enforces it; policy-bound proven both directions (KB-25/26). Round-1's MED flag cashed out.
- L-13 merge-gate cascade (pull-review × branch-protection): **HIGH as a lane, 0 crossings** — headline verdict gate-inflation-only: official=submit-time write-access test (KB-34), reader approvals cosmetic to the gate; merge 405 with and without the approval (A-52).
- protected-branch enforcement: **LOW-MED** — airtight live (owner rejected, force guard independent); the designed seam is PR intake (A-47/KB-31); remaining value moved to merge-side (L-21).
- web boundary residuals (org web settings, CSRF exempt set, router deformations): **LOW** — all closed (A-42..44).
- LFS residuals + public-only token branch: **LOW** — fail-closed everywhere (A-48/49); verify strictness quirk deposited (KB-32).
- packages/container: **LOW** — push parity clean (A-50), private-owner dynamic proven (A-51).
- instrument seam: admin-visibility silent no-op (KB-35) — restore-hazard, LOW-MED ops value.
