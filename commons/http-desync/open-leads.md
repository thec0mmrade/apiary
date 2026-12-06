# HTTP desync — open leads (dated landmarks)

## Active

- **2026-12-04 · current stacks · HAProxy obs-fold × fold-as-real-header back-end (I5)**
  HAProxy stream-splits on obs-fold; needs a back-end that parses folded lines as real headers (lighttpd-legacy class). Next action: obtain a lighttpd-class back-end (container exits immediately in the prior environment — retry with a different image/build).
- **2026-12-05 · nginx 1.27 / Tomcat 9 · dual matching CL as front-end arming condition**
  Redis-side confirmed dual matching CL as a poison-queue arming condition (lab fixture analog); whether any real h1 stack treats dual *matching* CL with drift remains untested on live stacks (Redis finding suggests the pattern family is live in current code). Next action: probe strict front-ends with dual matching CL + measurable back-end state.
- **2026-12-05 · any TCP target · side-thread socket-ownership survey (I5)**
  Generalized family question from the memcached logger finding: which servers hand live client sockets to non-owner threads? (watch/monitoring/logging/export features). Next action: survey `event_del`-equivalent + hand-off patterns per target before probing.

## Decayed

(none yet)
