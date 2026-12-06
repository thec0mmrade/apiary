# HTTP desync — known behaviors

Facts verified 2026-12-04 (`tests/tier1-matrix/`, `tests/tier2-run/`, PortSwigger Academy labs).

## Parser agreement/disagreement (verified pairings)
- Published desync-pack triggers (TE: gzip, multipart/byteranges, dual matching CL, `Transfer_Encoding`, Upgrade: websocket, `Range: ,`, obs-fold-hidden CL, GET-with-body) are refused at the front-end by hardened stacks: nginx 1.27, Apache httpd 2.4, HAProxy 2.9 all refuse or forward-and-drain. Confirmed across 3 stacks.
- HAProxy 2.9 accepts obs-fold raw, ignores it for framing, splits the client stream (client-stream split, NOT upstream desync vs nginx — nginx drains). Apache *unfolds* obs-fold into the previous header's value (never framing). HAProxy × {nginx, Apache, Node} fold-desync: refuted for all pairings.
- Both HAProxy and Apache: leading CRLFs tolerated identically; bare-CR rejected; NUL in header name rejected; space-before-colon CL rejected (Apache) / HTAB delimiter accepted (both). First-byte protocol sniffing (memcached-style) confirmed in memcached only.
- Academy lab stacks (nginx front-ends): front-end `Connection: close` behavior varies per lab instance; pipelined bytes discarded on some, forwarded on others — model per instance before attacking.

## Weaponization geometry (proven in labs)
- Stacked-response problem is real: complete-request smuggles' queued unsolicited responses were never delivered across 8 probes (lab 6).
- Dangling-byte/absorption family works: one-body-byte-dangling smuggle with CL == victim byte-length → victim headers become inert body, victim response delivers the smuggled response (lab 6 admin capture; independently re-derived vs the source research).
- Minimal-prefix smuggles (corrupt the *next* request's line) complete and are tracker-visible; CL-bearing complete-request smuggles dangle (lab 1's failure mode).

## Environment note
- Lab instances (web-security-academy.net) are per-session; solved-banner state markers (`is-solved`/`is-notsolved` in HTML) are reliable deterministic oracles.
