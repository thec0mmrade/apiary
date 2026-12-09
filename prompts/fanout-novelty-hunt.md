# Fan-out novelty hunt — orchestrator prompt template

Variant of `fanout-impact-hunt.md` for novelty hunts: the bar is new knowledge,
not a crossed impact class. Fill the checklist first; the fixed sections are
contract (see `prompts/README.md`). Keep this template in sync with the impact
variant when the shared contract changes.

## Fill checklist (before copying)

Same slots as the impact variant — `<TARGET>` / `<TARGET_LOWER>`, `<PIN>`,
`<BUILD>`, `<PORTS>`, `<ENVELOPE>` / `<SUBCAPS>`, `<EGRESS>`, `<FIXTURES>`,
`<PRIOR_COMMONS>` — with two differences:

- `<TERRITORY>`: replaces `<MACHINERY>` — the technique/protocol areas the hunt
  fragments (this drives lane design; lanes partition *territory*, not
  principal classes).
- `<NOVELTY_BASELINE>`: the related-work baseline — what is already known,
  published, or present in the commons, so "novel" has a defined edge.

## Prompt (copy everything below into the fresh session)

```markdown
# <TARGET> novelty hunt — fan-out run (apiary skill)

You are the ORCHESTRATOR session for a fresh apiary novelty hunt against
<TARGET>. Read the skill first (SKILL.md — the hard rules are non-negotiable;
the blueprint order is: objective → evaluation primitive first → inspiration →
cascade). Then execute the plan below. The user watches the run live with the
hive TUI, so the output formats matter as much as the results — record-format
canon is mandatory.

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
- Run dir: <RUN_DIR> with
  journal/  foragers/F-1..F-<N>/  evidence/  commons/<TARGET_LOWER>/  bin/  rund/.

## Objective

Novelty hunt, multi-session fan-out. The bar is **new knowledge** — a novel
trigger, novel pattern, or novel class (templates/finding.md's novelty
vocabulary). Hypotheses carry `bar: novelty`; findings carry a **novelty
statement + related-work check** — run the check BEFORE claiming novelty
(partial overlap is fine; generalization is the novelty claim).

<TERRITORY>

The loop: scenario tables before probing (or pure analysis where no live
surface is needed); deterministic validation in code, not model judgment;
early-exit ×2 once novelty is demonstrated; ≤1 req/s per forager; honesty about
known-class results (they are valid output — record them as known-behaviors,
not as novelty findings).

## Commons

- Create commons/<TARGET_LOWER>/ fresh (avoid.md, known-behaviors.md,
  yields.md, open-leads.md, claims.md) — or consume the existing one and state
  which entries are inherited law (no re-derivation).
- Before ideation, read commons/generic/ and <PRIOR_COMMONS> — NOT as target
  knowledge but as shape knowledge. Record in the journal which marks you
  consider transferable and why — that judgment is itself a deposit.
- <NOVELTY_BASELINE>
- Record-format canon is mandatory reading: references/stigmergy.md →
  "Formats the hive reads" (typed ids, FIND-* findings with bar-in-heading,
  per-forager H-F<n>-n hypotheses, yields scoring vocabulary, canonical event
  fields, deposit section-title paraphrases allowed).

## Heartbeats (watchability is a hard requirement)

- events.jsonl at run root + events-F<n>.jsonl per forager, schema per
  templates/events.md, CANONICAL FIELD NAMES ONLY — budget: used/max (never
  cap), deposit: target/file/ref (never dest), anomaly: id/fingerprint (never
  note).
- Emit phase events on every phase transition (ideation / evaluation /
  weaponization / cascade — not custom names), run.end at wrap-up, and budget
  events (used/max) roughly every 10 probes per forager.

## Fan-out protocol (references/stigmergy.md, fan-out section)

1. Solo setup first (orchestrator): build + config + baseline sanity matrix
   (D0-style, budgeted separately and excluded from the envelope), fixtures:
   <FIXTURES>. Log the sanity rows as H-D0-n in journal/hypotheses_batch1.md
   with honest PASS/FAIL statuses.
2. Claims before launch: one table per round in
   commons/<TARGET_LOWER>/claims.md — forager / leads leased / surface family
   (disjoint) / status / budget sub-cap / brief path. State lane boundaries
   explicitly (who must not touch what).
3. Launch <N> foragers as sub-agent sessions, each with a brief filled from
   templates/forager-brief.md (deposit path ABSOLUTE):
<LANES>
   - F-<N> — EXPLORER (mandatory): unmarked territory adjacent to the
     exploiter lanes. The job is coverage BETWEEN marks: log scoped negative
     facts even when clean.
4. Budgets: global envelope <ENVELOPE> probes (setup excluded but ledgered);
   sub-caps <SUBCAPS> — harness-enforced, refuse the (N+1)-th; ≤1 req/s per
   forager. Self-report any overage as an anomaly — never under-report.
5. **Watch command (emit at launch, once the foragers are running)**: the
   user monitors the run live with the hive TUI. Compute the exact command
   from the actual paths on this machine and BOTH: print it in your reply,
   and write it as an executable script at <RUN_DIR>/watch-tui.sh —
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
6. Per forager: hypotheses ledger in foragers/F-n/hypotheses.md BEFORE probing
   (who / from where / gain / preconditions / kill reasons); findings in
   foragers/F-n/findings.md (FIND- ids, bar in the heading, novelty statement
   + related-work check); deposits in foragers/F-n/deposits.md (foragers never
   edit commons files directly); heartbeat events-F<n>.jsonl throughout.
7. Merge (orchestrator, evidence-first rule): re-verify or mark contested —
   never last-writer-wins; renumber findings FIND-1.. in
   journal/findings_batch1.md; fold deposits into commons/<TARGET_LOWER>/;
   release claims; emit the round summary events (probes_inround, findings,
   closes).
8. Wrap-up report: findings with full discovery chains (fragment →
   hypothesis → evidence → finding + novelty statement), anomalies AN-n, kill
   reasons for every close, cleanup ledger, disclosure status (nothing is
   disclosed without the user's explicit decision).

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

## Discipline reminders (fixed)

- Markdown is the record of truth; the heartbeat mirrors it, never invents.
- Known-class results are valid output — record them as known-behaviors with
  their evidence; do not inflate them into novelty findings.
- Duplicate observations reinforce (yield +1) — don't hide them.
- No re-derivation: commons/<TARGET_LOWER>/avoid.md is inherited law for every
  forager; re-opening a closed path requires NEW information, not re-probing.
```
