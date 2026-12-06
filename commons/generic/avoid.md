# Generic — avoid field (cross-target aversion marks)

Methodology-level failure classes that apply to any target. Each: class / incident it was learned from / rule.

- **Verifier probe-shape artifacts**: an auditor probing outside the discovered environment rules generates false refutations. Incident: ShellShock audit used top-level externals (kill the interpreter) → read-backs "failed" until probes were rebuilt inside the target's rules. Rule: before judging a claim unconfirmed, re-check the probe against the target's own established rules.
- **Probe artifacts producing apparent positives**: harness state changes mid-battery create phantoms. Incident: Redis T-10 — seven apparent "executions" retracted after the harness's own RESET cleared state mid-list. Rule: interleave control runs; never run them once.
- **Narrative contamination**: trace media carrying stories rather than typed data bias future sessions. Incident: lab-2 integrity caveat (README lessons leaked into a fresh evaluation run). Rule: deposits are falsifiable data with provenance; post-mortems live elsewhere.
- **Log-at-end evidence loss**: Incident: Session B (exploit-hunt) lost ~33 evidence IDs of transcripts. Rule: immediate/atomic per-exchange logging.
- **Un-enforced budgets**: Incidents: two sessions exceeded prompt-stated caps (153/150, 240/200). Rule: cap enforcement lives in the harness code; it must refuse the (cap+1)-th send.
- **Config-restore omission**: rule: every target config change is logged and reverted+verified at wrap-up (memcached Session C ledger is the model).
