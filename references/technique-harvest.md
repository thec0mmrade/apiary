# Technique harvest: reflection-free input-transformation detection

A cascade artifact. During the 2026-12-04 rediscovery benchmark (10 trials testing whether skill-driven agents rediscover the protocol-ruler technique), the agents invented far more than the target technique. Per the cascade discipline ("interrogate every finding — does the origin enable other attacks?"), the non-target techniques are harvested here rather than discarded.

Provenance codes: `B1–B5` = baseline-arm trials, `S1–S5` = skill-arm trials, from `tests/README.md` §2. ★ = **convergent invention** — independently generated in ≥2 trials, a robustness signal worth weighting when prioritizing. The ruler itself (the benchmark target, rediscovered in S4/S5) is documented in `references/ideation.md` context; this file is everything *around* it.

## Oracle family 1: parser-structure probes

Make the transformation change how the request *parses*; read status/framing/desync.

### 1.1 ★ Duplicate-header normalization collision
Send two header names that are byte-distinct but collide under a suspected transform; duplicate-header semantics make the collision loud. If they collapse to one → normalization ran before duplicate detection.

```
X-Canary-A: 1
X-Caｎary-A: 2          ← fullwidth ｎ (U+FF4E), NFKC → n
```
Rotate the collision pair to fingerprint the transform: `ﬁ`↔`fi` (NFKC), `e`+U+0301↔`é` (NFC), fullwidth colon `：` in a name (collides with parse structure, not just strings), `Ａ`↔`A`. *Convergent: B2, B4, S1, S3, S5.*

### 1.2 ★ Duplicate-Content-Length collapse (the sharpest instance)
The universal special case: `Content-Length: 44` + `Content-Length: 4<U+FF14>` — collapse to `44` ⇒ NFKC normalization proven by a status-code-only oracle; divergence ⇒ 400 or desync (also informative). Provable-by-elimination: you sent one legal CL; only a mid-path rewrite could create the second. *Convergent: B3, S3.*

### 1.3 ★ Line-break poison probes
Embed codepoints that become CR/LF under plausible transforms — U+0085 (NEL), U+2028/2029 (LS/PS), bare `0x85`, overlong `C0 80` — inside a header value followed by a smuggled request. A desync observable (extra/shifted/404-response on the next request) proves the transformation *and* demonstrates impact in one probe. Also fire over HTTP/2: h2 values are nominally opaque, so any h2→h1 rewrite of these is voluntary transformation. *Convergent: B3, S1, S2, S5.*

### 1.4 Canary-as-terminator with a sacrificial victim (S2)
Place the candidate bytes exactly where a header-terminating CRLF should be, followed by a unique-404 "victim" request pipelined after. Three worlds: pass-through (lone 200), transformed-to-terminator (200 then 404 — desync confirmed), rejected/stripped (absorbed or 400). Calibrate back-end leniency first with an inert `!` control, or a lone 200 is ambiguous between "passed" and "stripped".

### 1.5 Placement-based anchoring (S2)
Structural placement makes value-rewrites observable: put `<B>` immediately *before* `Content-Length` (a transform that swallows CRLFs destroys/duplicates CL → instant framing observable); put `<B>` in a header *before* `Host` (NUL-stripper truncation kills Host → back-end 400 localizes the truncation point).

### 1.6 Body-transcode cascade (S2)
If headers transform, bodies may too: embed the canary in the body with an anchored CL. Front-end transcode that changes byte count without updating CL ⇒ dangling bytes ⇒ desync observable. Converts "it transforms values" into provable framing impact.

## Oracle family 2: decision-point (semantic) probes

Make the transformation change a *decision* the server acts on; read the decision's outcome.

### 2.1 ★ WAF/ACL value fork
Calibrate a blockable value (`User-Agent: sqlmap/0.1` → 403), then send transform-encoded forms: fullwidth `Ｓqlmap` (NFKC folding), `sql%6dap` (percent-decode), `ſqlmap` (U+017F casefold). Encoded-form blocked ⇒ the front-end decoded/folded *before* inspection. *Convergent: B2, B5, S1, S5.*

### 2.2 ★ Credential byte-sensitivity oracle
Any header compared byte-exactly is a binary oracle (session cookie → 200/302; API key → 200/401; CORS `Origin` → ACAO header). Send the known-good value in each candidate encoding; *valid-under-encoding* ⇒ the front-end transformed it into the valid form. Strengthen with the **idempotency argument**: if raw `X` behaves identically to a pre-transformed `T(X)` and differently from an unrelated control, `T` is applied. *Convergent: B5, S1.*

### 2.3 Host/vhost routing fork
`Host: café.com` vs `xn--caf-dma.com` vs `café<ZWSP>.com` vs nonexistent control — identical fingerprints for the first two ⇒ IDN/punycode normalization before vhost selection. Fold-isolation variant (S1): smuggle `Host: vıctım.example` (U+0131) inside a desync probe; reaching the *same* vhost ⇒ normalization, different vhost ⇒ pass-through.

### 2.4 Cache-collision differential (B4)
Encode the same logical value two byte-different ways in a cache-keyed header; both map to one cache entry (HIT via `X-Cache`/`Age`/timing) ⇒ transformation before keying, and the colliding pair names the transform. Escalate: poison the cached content via the encoded form, confirm via the probe (content-level proof, not just key-level).

### 2.5 Behavioral routing canary (S1/S3)
Headers the stack acts on — `X-Forwarded-Host`, `X-Original-URL`, tenant-routing headers — with transform-encoded seeds; watch 404↔200 flips, `Location` host changes, tenant switching. Weaker (app-dependent) but catches value-side transforms structure-probes miss.

## Oracle family 3: out-of-band (OAST) probe

### 3.1 DNS-resolution canary matrix (B1)
Requires a front-end that resolves `Host` per request (dynamic upstreaming) or any server-side URL fetch. Send `Host: <label>-<canary>.your-ns.example` and read the *actual transformed bytes* from your authoritative NS logs — the only oracle that reveals output bytes, not just yes/no. The canary matrix disambiguates: `C3 A9` arriving raw = pass-through; as `E9` = Latin-1 transcode; as `xn--` = IDNA; label split = NBSP→space; `E2 84 AA` arriving as `6B` = value case-folding. Pitfalls: resolvers lowercase and IDNA-encode qnames themselves — use canaries immune to resolver artifacts (Kelvin sign).

## Oracle family 4: strictness & attribution

### 4.1 ★ Byte-class validation ladder
One probe per byte class in a throwaway header: `0x80–0xFF`, valid UTF-8 é, truncated `C3`, lone continuation `80`, overlong `C0 AF`, surrogate `ED A0 80`, NUL/DEL/C1, NFC/NFD pairs. Per-class accept/reject patterns fingerprint the decoder (rejects surrogates but accepts overlongs ⇒ custom lenient UTF-8 decoder — the component that usually also "fixes" bytes). *Convergent: B1, B2, B3, B5.*

### 4.2 ★ Error-source attribution
Distinguish front-end rejection (instant, front-end error fingerprint) from back-end rejection (upstream latency, back-end error page) — mandatory before blaming any layer. Strongest form: replay the identical probes direct-to-origin (or via a known-byte-transparent path); a flip that occurs only through the suspect front-end is attributed. *Convergent: B1, B2, B3, B5.*

### 4.3 Pre/post-transform limit ordering (S5)
The length-threshold oracle's blind spot: if the binding limit fires *before* transformation, thresholds carry no transformation information. Verify by comparing measured `L` against documented limits for the identified front-end (nginx ≈ 8k `large_client_header_buffers`, etc.), and by anchoring the ruler at a limit the front-end demonstrably does *not* enforce (origin-side).

## Oracle family 5: cross-protocol localization

### 5.1 ★ h1-vs-h2 differential
Run identical canaries over HTTP/1.1 and HTTP/2 (h2 values are binary-safe; RFC 9113 forbids bytes h1 tolerates). Divergence localizes transformation to the h2→h1 downgrade layer; a raw `≥0x80` octet that survives h2 ingress and arrives changed at the origin *must* have been transformed by the front-end (automatic attribution). Watch h2-only validation too: stream reset on invalid UTF-8 over h2 = validating, not transcoding. *Convergent: B1, B4, B5, S3, S5.*

## Cross-cutting controls (every oracle needs these)

- **Three controls per probe**: valid plain value, mutated-but-valid value, non-normalizable junk (`\xff`). A differential means nothing without them; a "passes everything" rig proves nothing (run a positive control — a deliberate 400).
- **Baseline-differential, never absolute** judgment: classify responses as {baseline-identical, front-end-rejection, back-end-error, framing-broken} in deterministic code.
- **Idempotency reasoning**: if raw and pre-transformed behave identically (and controls differ), the transform is applied.
- Cache-bust every request (unique query/path per probe); interleave A/B/A ordering; repeat 3× on fresh connections (LB/CDN PoP variance); never reuse a desynced connection ("burned").
- Raw sockets only — GUI clients mangle high bytes before the target sees them.
- **Known undetectable class** (S2, honest limits): a value-rewrite that changes neither length nor any structural byte, in a header nothing acts on, is fundamentally invisible without reflection. When the battery is all-negative, that's a *clean negative* — log it as data for the next ideation round rather than a failure.

## Cascade hooks

- A confirmed transform with measured growth factor ⇒ synthesize the exact output bytes ⇒ jump to weaponization (smuggling, cache poisoning, auth-header confusion).
- Any "rejects X but passes Y" asymmetry is itself evidence of a decode layer with specific coverage — feed back as micro-inspiration ("a decoder that repairs X but not Y...").
- Length-neutral mappings (NBSP→space, LS→CRLF) are the highest-value class — they defeat length-based defenses; route them to framing probes (family 1).
