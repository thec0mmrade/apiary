# Finding record

A finding = a proven hypothesis with proven security impact on a specific target, with the full discovery chain attached. This is the unit you report to the user, to programs, and back into the cascade.

```markdown
## F-0004  [status: impact-proven | reported | triaged | published | duplicate]

**Target**: redacted-bank.com (program: <program/VDP name + scope ref>)
**Impact bar**: which class was crossed — e.g. I1 authorization breach · I2 disclosure · I3 memory corruption · I4 persistent exhaustion · I5 cross-client integrity — or "below-bar close (kill reason)"
**Attack class**: HTTP desync → Response Queue Poisoning (CL.0-like trigger)
**Novelty**: novel trigger / novel pattern / novel class / known-class-new-vector

### Discovery chain
- Inspiration fragment: "<exact fragment>" (RFC 2616 §19.2)
- Hypothesis: H-0007-003
- Evidence: E-000120 … E-000134
- Cascade lineage: ← derived from F-0002 (Shared-Parser Confusion observation) / none

### Proof
- **Trigger**: <full request>
- **Payload**: <full request>
- **Victim request**: <full request>
- **Victim response fingerprint**: <deterministic fingerprint, validated by code>
- **Impact evidence**: <what was captured — redacted per evidence-log rules>

### Deterministic validation
- [ ] Baseline consistency verified (N repeats)
- [ ] Probe on separate connection
- [ ] Success criterion evaluated in code, not by model judgment
- [ ] Fingerprint matches victim-response check passed
- [ ] Early-exit: impact stopped escalating at first proof
- [ ] Rate limit: ≤ 1 req/s/domain throughout

### Report
- Summary (2–3 sentences, lead with impact)
- Reproduction steps (deterministic, minimal)
- Remediation guidance (server/vendor, config-level if known)
- Novelty statement + related work check (search before claiming novelty)
```

## Rules

- **Provenance is mandatory.** A finding without its discovery chain is orphaned — the cascade and the report both need it.
- **Heading variants (both read by the hive):** the template form `## F-0004  [status: …]` above, or the live agent form `## FIND-4 · I5 · <one-line statement>` — bar and status words may live in the heading (`REFUTED` / `protective` → refuted, `CLOSED` → parked). Ids are either `F-NNNN` or `FIND-*`; anything else that looks like a `Word-Word` heading is a section title, not a record.
- Run the **related-work check** before claiming novelty (the source research's author describes the "scary moment when you google it" — closest published analogue for Shared-Parser Confusion was Orange Tsai's Apache Confusion Attacks; partial overlap is fine, generalization is the novelty claim).
- Vendor/implementation attribution: name the server/product when confident (e.g. "traced to F5 Big-IP", "Citrix NetScaler misconfiguration") — programs route faster with it.
- Status flows: `impact-proven → reported → triaged → published`. A `duplicate` finding still feeds the cascade (it tells you the class is crowded; push the *next* branch).
