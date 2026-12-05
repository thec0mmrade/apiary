# Evidence log

Raw, append-only record of every probe and response pair, keyed so findings and hypotheses can reference it. Deterministic validation reads from here — never from a model's summary.

## Entry format

```markdown
### E-000123  (H-0007-003 / target: redacted.gov / 2026-12-04T14:22Z)

**Baseline (consistent across N repeats):**
```
GET / HTTP/1.1
Host: redacted.gov
```
→ `HTTP/1.1 302 Object Moved`

**Candidate pairing (probe on separate connection):**
```
GET / HTTP/1.0
Transfer-Encoding: gzip
Content-Length: N

X
GET / HTTP/1.1
Host: redacted.gov
```
→ probe response: `HTTP/1.1 405 Method Not Allowed`   ← DIFFERS from baseline → FLAG

**Classification attempt:**
```
<flagged trigger> + TRACE body payload
```
→ `HTTP/1.1 501 Not Implemented`   ← third unique response → class: CL.0-like
```

## Conventions

- **Append-only.** Never edit an entry; supersede it with a new one that references the old ID.
- **Full requests and responses**, headers and body, including response headers that later turn out to matter (e.g. `Connection: close`, `Akamai-Cache-Status`).
- Record **timing metadata** (send time, response time) — timing hypotheses during cascade need it.
- Record **probe ordering and connection identity** — contamination effects depend on it, and deterministic validation checks it.
- Anomalies get an entry too, tagged `type: anomaly` with the fingerprint that caught them (e.g. `text/binary-blend`, `double-html`, `inline-headers`, `clean-double-response`, `varying-status`).
- Sensitive data captured incidentally (live user tokens/cookies): record its *presence and shape*, redact values, and note it for immediate reporting/early-exit. Do not collect more than proves impact.
