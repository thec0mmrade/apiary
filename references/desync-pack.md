# Domain pack: HTTP desync / request smuggling research

A worked example of the full methodology applied to one attack class, with the domain-specific facts needed to run it well. Primer: desyncs occur when websites funnel HTTP requests over a shared HTTP/1 connection to the back-end; weak request isolation in HTTP/1.1 lets an attacker who finds a desync trigger alter *other people's* requests.

## Defining "novel" in this domain

Novel desync research = discovering:

- **Novel desync triggers** (e.g. `Expect: 100-continue`)
- **Novel desync patterns** (e.g. V-H / H-V scenarios; dual-matching CL headers)
- **Novel desync classes** (e.g. 0.CL)
- **Novel weaponization techniques & enhancements** (e.g. RQP, the HEAD gadget, the dangling-byte technique)

Calibration:

- A trigger that works on **multiple different HTTP servers** is a significant discovery, not a one-off implementation bug.
- Pointing AI at a server codebase yields original-but-worthless vectors (they don't survive realistic front-end/back-end pairings). A vector is "just a research lead" until **proven on a live, third-party website** within authorized scope.

## Ideation configuration

- **Prompt framing** (note: no "desync"/"smuggling" keywords): *"Create HTTP requests that surface state-machine/connection/buffer bugs in webservers. Novel techniques only."*
- **Corpus**: all HTTP RFCs (9110/9112/7230-7231/2616/1945/8446...), plus SMTP RFCs (framing bugs transfer across protocols). Fragment into 1–3 sentence pieces.
- **Rule-out list** (update continuously): CL.TE, TE.CL, TE.TE, CL.0, plain duplicate-CL with different values, `Transfer-Encoding: chunked` + HTTP/1.0 (the obvious combo), `Expect: 100-continue`, and everything listed in the PortSwigger Request Smuggling topic.
- In the source research: 138 RFCs → 15,000 fragments → 30,000 unique vectors after dedupe.

## Evaluation configuration

- **Core primitive**: contamination detection — a benign probe whose response is consistent (`GET /` → `200 OK`), sent on a separate connection alongside the candidate; **any** change in the probe's response = flag. Expectation-free: detects unknown desync classes too.
- **Classification**: pair flagged triggers with known formats (CL.0 victim, `GET / HTTP/777` → expect 505, TRACE body, HEAD 404) to elicit third unique responses and map to known classes.
- **Permutations**: path swaps (`/nul`), method case, header-case and whitespace tweaks (`Expect :\t100-continue`), repeated probes for determinism, escalation to combining random triggers over time.
- **Anomaly layer** (fingerprints kept as *data*):
  - Text/binary blend in response body → memory leak hint
  - Double `<HTML>` in a response → second response hint (Response Forking)
  - Inline HTTP headers inside a response body → second response hint
  - Randomly varying status codes for identical probes
  - **Clean-vs-dirty double responses** (below)

## Novel triggers found by the methodology (calibration set)

From the source research — real triggers the system confirmed viable:

```
GET / HTTP/1.0
Transfer-Encoding: gzip

Upgrade: websocket

CONNECT / HTTP/1.1

OPTIONS / HTTP/1.0
Expect :\t100-continue

POST / HTTP/2              (no content-length; single-packet attack context)

Content-Type: multipart/form-data; boundary=x
Content-Type: multipart/byteranges;        ← the highest-yield one (200+ sites)

Transfer_Encoding: chunked                 (underscore variant)

Range: ,

OPTIONS *?xyz HTTP/1.1                     (also an early-response gadget on Apache, non-default config)

A: BBB…{6556}                              (overlong header)

Get / HTTP/1.1                             (mixed case)

Content-Length: 1
Content-Length: 1                          (dual MATCHING CL — see below)

POST /HTTP/1.1                             (missing space)
x x
Content-Length: 1

GET / /                                    (double path → memory leak / Response Forking seed)

Early-data: 1                              (without Pre-Shared-Key)

DELETE / HTTP/1.1
Max-Forwards: 0
```

The star: `Content-Type: multipart/byteranges; boundary=BOUND` + `Content-Length: N` — inspired by RFC 2616 §19.2, worked across multiple server implementations (including a US bank, an airport running F5 Big-IP, and a zero-day in Apache Traffic Server via a related chain). Note the AI's *first* structural guess (payload after the multipart terminator in the body) failed on every target; the winning form was plain CL.0. **Let evaluation, not plausibility, pick the winner.**

## Weaponization configuration

- Target technique: **RQP** (Response Queue Poisoning) — make the site lose track of which response belongs to which user; attacker receives other live users' responses (sessions, API keys).
- Model failure modes to design around: see `references/weaponization.md` (pipelining false positive, connection-reuse, giving up, semantic confusion).
- Deterministic gates: agent provides trigger/payload/victim-request/fingerprint/code; code validates success against captured evidence. Zero-FP target.

### The stacked-response problem

When the back-end unexpectedly sends two responses, the front-end may over-read into the second, see more data than expected, and reset the connection — a race that breaks RQP. Brute-force (maximum request volume) is unreliable and risks DoS defenses or downtime.

### The dangling-byte technique (the fix)

Send the smuggled request **missing its final byte** (a partial request):

```
POST / HTTP/1.1
Content-Type: multipart/byteranges;
Content-Length: 123

POST /smuggled HTTP/1.1
Host: example.com
Content-Length: 1
```

The back-end's second response isn't generated until the *victim's* request completes the dangling byte — eliminating the race entirely. Extremely effective on every target with a method-agnostic back-end. Found by an autonomous sub-loop: brainstorm ~16 RQP-enhancement hypotheses (request timing, request mechanics, response timing, response buffering) → autonomously test every hypothesis on every target → exactly one survived. **Trust survivorship over intuition.**

## Clean-vs-dirty probes (evaluation upgrade)

Two probes can both yield two responses; the difference is in the probes:

- **Dirty** (ambiguous framing — unremarkable):
  ```
  GET / HTTP/1.1
  Content_Length: 5        ← underscore, ambiguous body length

  X Y Z                    → two responses: expected, uninformative
  ```
- **Clean** (RFC-compliant, unambiguously ONE request — a double response here is significant):
  ```
  get / HTTP/1.1
  Content-Length: 5

  X Y Z                    → two responses: other servers will read it as ONE → desync-prone
  ```

Flag **clean requests that get two responses**. This check caught a Meta server treating dual *matching* `Content-Length` headers as CL:0 — a novel desync pattern that led to a compromised SSO server and, eventually, a bank compromise traced to a Citrix NetScaler misconfiguration.

## Defense (for the report's remediation section)

- Never use upstream HTTP/1.1 — use HTTP/2+ end to end.
- If forced to HTTP/1.1 upstream: allow-list HTTP methods on both front-end and back-end; and a separate allow-list for which methods may carry a body (POST only, maybe PUT/PATCH). GET/HEAD/OPTIONS must never have a body.

## Reference implementations

- HTTP Terminator source: https://github.com/portswigger/http-terminator
- HTTP Request Smuggler (quick single-target testing, includes the best new vectors): https://github.com/portswigger/http-request-smuggler
- Turbo Intruder (high-volume request sending; MCP interface in settings): https://github.com/portswigger/turbo-intruder
- Param Miner (protocol-ruler header analysis): https://github.com/portswigger/param-miner
