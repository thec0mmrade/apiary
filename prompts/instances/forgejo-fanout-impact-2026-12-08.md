# Forgejo impact hunt — fan-out run (apiary skill, v1.5)

> Instance of `prompts/fanout-impact-hunt.md` · skill v1.5 · 2026-12-08 ·
> pin forgejo v17.0.2 · no template deviations.

You are the ORCHESTRATOR session for a fresh apiary impact hunt against Forgejo.
Read the skill first (SKILL.md — the hard rules are non-negotiable; the blueprint
order is: objective → evaluation primitive first → inspiration → cascade). Then
execute the plan below. The user watches the run live with the hive TUI, so the
output formats matter as much as the results — record-format canon is mandatory.

## Target

- Forgejo, built FROM SOURCE at pinned tag **v17.0.2** (verify the tag exists at
  run start; re-pin only if it does not, and record the change). SQLite build:
  `TAGS="sqlite sqlite_unlock_notify" make build` (or the documented equivalent);
  install the toolchain as needed and pin every toolchain version in
  `bin/BUILD.md` — the MinIO run's build notes are the model. Binary at
  `bin/forgejo`, config and data under `rund/`.
- Running at 127.0.0.1:3000 (web + API on one port). If SSH is enabled, bind it
  to 127.0.0.1:2222.
- **THE LOCAL INSTANCE IS THE ENTIRE AUTHORIZED SCOPE — no hosted services,
  ever.** This includes egress: outbound integrations (webhooks, migrations,
  image proxies, update checks) must point only at 127.0.0.1 or be disabled.
- Keep a target config ledger in `journal/config-ledger.md`: every config change
  logged, restored + re-verified before wrap-up, full cleanup ledger at the end
  (round D's MinIO cleanup ledger is the model: what was created, what was
  restored, what remains, why).
- Run dir: `/home/c0mmrade/Projects/Forgejo_Research` with
  `journal/  foragers/F-1..F-4/  evidence/  commons/forgejo/  bin/  rund/`.

## Objective

Impact hunt, multi-session fan-out. Find and demonstrate **I1 (authorization
breach), I2 (information disclosure), or I5 (cross-principal integrity)** in
Forgejo's multi-principal machinery:

- Principal classes: users, orgs, teams, sessions, access tokens (scoped PATs),
  OAuth2 applications, SSH keys, deploy keys, the admin API.
- Machinery: permission descent (instance → org → team → repo → unit), token
  scope enforcement, session/token authority equivalence on every route family.

The loop: scenario tables before probing; deterministic validation in code, not
model judgment; early-exit ×2 on bar crossings; ≤1 req/s per forager; honesty
about below-bar closes (they are valid results and get deposited).

## Commons

- Create `commons/forgejo/` fresh (avoid.md, known-behaviors.md, yields.md,
  open-leads.md, claims.md).
- Before ideation, read `commons/minio/` and `commons/generic/` — NOT as target
  knowledge (different server) but as shape knowledge. The transferable lessons:
  parentage-fallback families (FIND-1/4/5/6: any handler that derives a parent's
  authority from a child credential), same-authority boundary discipline
  (KB-17..22, the console lane), docs-vs-code seams, and the whole yields
  methodology. Record in the journal which marks you consider transferable and
  why — that judgment is itself a deposit.
- Record-format canon is mandatory reading: `references/stigmergy.md` →
  "Formats the hive reads" (typed ids, FIND-* findings with bar-in-heading,
  per-forager H-F<n>-n hypotheses, yields scoring vocabulary, canonical event
  fields, deposit section-title paraphrases allowed).

## Heartbeats (watchability is a hard requirement)

- `events.jsonl` at run root + `events-F<n>.jsonl` per forager, schema per
  `templates/events.md`, **CANONICAL FIELD NAMES ONLY** — budget: used/max
  (never `cap`), deposit: target/file/ref (never `dest`), anomaly: id/fingerprint
  (never `note`).
- Emit `phase` events on every phase transition (ideation / evaluation /
  weaponization / cascade — not custom names), `run.end` at wrap-up, and budget
  events (used/max) roughly every 10 probes per forager.

## Fan-out protocol (references/stigmergy.md, fan-out section)

1. **Solo setup first** (orchestrator): build + config + baseline sanity matrix
   (D0-style, budgeted separately and excluded from the envelope), fixture
   principals: 2 users + 1 org + teams with divergent repo permissions + repos
   with seeded content (public/private/internal). Log the sanity rows as
   H-D0-n in `journal/hypotheses_batch1.md` with honest PASS/FAIL statuses.
2. **Claims before launch**: one table per round in
   `commons/forgejo/claims.md` — forager / leads leased / surface family
   (disjoint) / status / budget sub-cap / brief path. State lane boundaries
   explicitly (who must not touch what).
3. **Launch 4 foragers** as sub-agent sessions, each with a brief filled from
   `templates/forager-brief.md` (deposit path ABSOLUTE):
   - **F-1 — management plane**: token lifecycle + permission descent.
     Access-token scope enforcement vs the UI's own authority; org/team
     membership resolution order; admin-API vs user-API privilege edges; any
     handler that derives a parent's authority from a child credential (the
     MinIO parentage-fallback shape — check List/Info/Delete-class handlers for
     it).
   - **F-2 — web↔API boundary**: session-cookie vs token authority on every
     route family; attachment/avatar/markup/raw endpoints; CSRF on
     state-changing web routes; single-port router sanity (does an API route
     answer on web paths and vice versa? the MinIO console KB-17..22 lane).
   - **F-3 — git data plane**: git HTTP smart-protocol authz per ref/branch;
     LFS authz; raw/archive/blame/blob endpoints; path handling (traversal,
     encoding, case); submodule and mirror edges.
   - **F-4 — EXPLORER** (mandatory): unmarked territory adjacent to F-1..F-3 —
     Actions (workflow runs, artifact/log access across repos), the packages
     container registry, pull-review/comment boundaries, org-level settings
     endpoints. The job is coverage BETWEEN marks: log scoped negative facts
     even when clean.
4. **Budgets**: global envelope **120 probes** (setup excluded but ledgered);
   sub-caps F-1 30, F-2 30, F-3 30, F-4 30 — harness-enforced, refuse the
   (N+1)-th; ≤1 req/s per forager. Self-report any overage as an anomaly
   (round D did — never under-report).
5. **Per forager**: hypotheses ledger in `foragers/F-n/hypotheses.md` BEFORE
   probing (who / from where / gain / preconditions / kill reasons); findings in
   `foragers/F-n/findings.md` (FIND- ids, bar in the heading); deposits in
   `foragers/F-n/deposits.md` (foragers never edit commons files directly);
   heartbeat `events-F<n>.jsonl` throughout.
6. **Merge** (orchestrator, evidence-first rule): re-verify or mark contested —
   never last-writer-wins; renumber findings FIND-1.. in
   `journal/findings_batch1.md`; fold deposits into `commons/forgejo/`; release
   claims; emit the round summary events (probes_inround, findings, closes).
7. **Wrap-up report**: findings with full discovery chains (fragment →
   hypothesis → evidence → finding), anomalies AN-n, kill reasons for every
   close, cleanup ledger, disclosure status (upstream is ACTIVE — nothing is
   disclosed without the user's explicit decision).

## Discipline reminders (the ones that bit MinIO)

- Markdown is the record of truth; the heartbeat mirrors it, never invents.
- Below-bar closes with kill reasons are valid results — deposit them as avoid
  rows with scoped evidence.
- Duplicate observations reinforce (yield +1) — don't hide them.
- No re-derivation: `commons/forgejo/avoid.md` is inherited law for every
  forager; re-opening a closed path requires NEW information, not re-probing.
