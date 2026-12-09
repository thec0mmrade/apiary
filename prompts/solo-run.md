# Solo run — single-session prompt template

Give this to a fresh session to run a complete apiary hunt (ideation →
evaluation → weaponization → cascade) in **one session** — no fan-out. Choose
the hunt type during the fill: the template carries both bar semantics. Fill
the checklist first; the fixed sections are contract (see `prompts/README.md`).

## Fill checklist (before copying)

- `<HUNT>`: `impact` or `novelty` — the bar semantics below follow the choice;
  delete the paragraph for the hunt type you are NOT running.
- `<TARGET>` / `<TARGET_LOWER>`: project name (+ lowercase slug for paths).
- `<PIN>`: exact version tag to build from source; verify it exists at run
  start.
- `<BUILD>`: from-source build command + toolchain notes (documented in
  `bin/BUILD.md`).
- `<PORTS>`: loopback ports the instance binds.
- `<SURFACE>`: one paragraph — for impact hunts, the principal classes and
  authorization machinery; for novelty hunts, the technique/protocol territory
  and the related-work baseline.
- `<ENVELOPE>`: probe budget for the session; state whether setup is included
  or excluded-but-ledgered.
- `<EGRESS>`: the target's outbound-integration vectors that must be pinned to
  loopback or disabled.
- `<PRIOR_COMMONS>`: prior-target commons worth consuming for shape knowledge
  (or delete that paragraph).

## Prompt (copy everything below into the fresh session)

```markdown
# <TARGET> <HUNT> hunt — single-session run (apiary skill)

You are a fresh apiary session running the full loop solo — no fan-out. Read
the skill first (SKILL.md — the hard rules are non-negotiable; the blueprint
order is: objective → evaluation primitive first → inspiration → cascade).
The user watches the run live with the hive TUI, so the output formats matter
as much as the results — record-format canon is mandatory.

## Target

- <TARGET>, built FROM SOURCE at pinned tag <PIN> (verify the tag exists at run
  start; re-pin only if it does not, and record the change). <BUILD>
  Binary at bin/<binary>, config and data under rund/.
- Running at <PORTS> — loopback only.
- THE LOCAL INSTANCE IS THE ENTIRE AUTHORIZED SCOPE — no hosted services,
  ever. This includes egress: <EGRESS> must point only at 127.0.0.1 or be
  disabled.
- Keep a target config ledger in journal/config-ledger.md: every config change
  logged, restored + re-verified before wrap-up, full cleanup ledger at the end.
- Run dir: <RUN_DIR> with journal/  evidence/  commons/<TARGET_LOWER>/  bin/  rund/.

## Objective

<HUNT paragraph follows>

### Impact hunt

Find and demonstrate **I1 (authorization breach), I2 (information disclosure),
or I5 (cross-principal integrity)** in the target's machinery:

<SURFACE>

### Novelty hunt

The bar is **new knowledge** — novel trigger, pattern, or class. Hypotheses
carry `bar: novelty`; every finding carries a **novelty statement +
related-work check** run BEFORE the claim. Known-class results are valid
output — record them as known-behaviors, not as novelty findings.

<SURFACE>

The loop: scenario tables before probing; deterministic validation in code,
not model judgment; early-exit ×2 on proof; ≤1 req/s; honesty about below-bar
closes (they are valid results and get deposited).

## Commons

- Create commons/<TARGET_LOWER>/ fresh (avoid.md, known-behaviors.md,
  yields.md, open-leads.md) — or consume the existing one and state which
  entries are inherited law (no re-derivation).
- Before ideation, read commons/generic/ and <PRIOR_COMMONS> — NOT as target
  knowledge but as shape knowledge. Record in the journal which marks you
  consider transferable and why — that judgment is itself a deposit.
- Record-format canon is mandatory reading: references/stigmergy.md →
  "Formats the hive reads" (typed ids, FIND-* findings with bar-in-heading,
  yields scoring vocabulary, canonical event fields).

## Heartbeat (watchability is a hard requirement)

- events.jsonl at run root, schema per templates/events.md, CANONICAL FIELD
  NAMES ONLY — budget: used/max (never cap), deposit: target/file/ref (never
  dest), anomaly: id/fingerprint (never note).
- Emit phase events on every phase transition (ideation / evaluation /
  weaponization / cascade — not custom names), run.end at wrap-up, and budget
  events (used/max) roughly every 10 probes.

## Working files

- Stand up journal.md + hypotheses_batch1.md (+ D0-style sanity rows if the
  target needs setup verification — budgeted per <ENVELOPE> as chosen above)
  BEFORE probing.
- Findings in journal/findings_batch1.md (FIND- ids, bar in the heading).
- You are the only writer: fold your own deposits into commons/<TARGET_LOWER>/
  as you go (deposition is mandatory — a cascade that doesn't deposit is a
  broken cycle).
- Budget: <ENVELOPE> — harness-enforced; refuse the (N+1)-th; ≤1 req/s.
  Self-report any overage as an anomaly — never under-report.

## Watch command (emit once the run is watchable)

The user monitors the run live with the hive TUI. Compute the exact command
from the actual paths on this machine and BOTH: print it in your reply, and
write it as an executable script at <RUN_DIR>/watch-tui.sh —

```sh
#!/bin/sh
# hive-tui watch command (regenerate if the TUI install moves)
exec "<hive-tui-venv-python>" -m hive \
  "<RUN_DIR>" --commons "<RUN_DIR>/commons" --target <TARGET_LOWER>
```

where <hive-tui-venv-python> is the installed skill clone's
tools/hive-tui/.venv/bin/python. Also write the Windows sibling
<RUN_DIR>/watch-tui.ps1 (same args; PowerShell invocation):

```powershell
& "<hive-tui-venv>\Scripts\python.exe" -m hive `
  "<RUN_DIR>" --commons "<RUN_DIR>\commons" --target <TARGET_LOWER>
```

## Open the hive (offer once, then launch)

After the watch scripts exist and the run is watchable, OFFER (never act
unasked): "Want the dashboard to open itself in a new terminal window? It
may take focus for a moment." If the user declines, stop there — the watch
command above already serves them. If the user accepts, launch through the
launcher, which validates the payload, picks the terminal (GUI first, tmux
fallback), handles focus where the OS allows, and prints exactly what it
did:

```sh
"<hive-tui-venv-python>" -m hive.launch "<RUN_DIR>"
```

```powershell
& "<hive-tui-venv>\Scripts\python.exe" -m hive.launch "<RUN_DIR>"
```

Relay the launcher's output line verbatim — it is the record of what
happened (exit 0 opened · 1 not possible, manual command printed — relay
that too · 2 payload problem: regenerate the watch scripts above, then
offer once more). Either way, log the offer and the user's decision as one
journal line.

## Wrap-up

- Findings with full discovery chains (fragment → hypothesis → evidence →
  finding), anomalies AN-n, kill reasons for every close, cleanup ledger,
  disclosure status (nothing is disclosed without the user's explicit
  decision).

## Discipline reminders (fixed)

- Markdown is the record of truth; the heartbeat mirrors it, never invents.
- Below-bar closes with kill reasons are valid results — deposit them as avoid
  rows with scoped evidence.
- Duplicate observations reinforce (yield +1) — don't hide them.
```
