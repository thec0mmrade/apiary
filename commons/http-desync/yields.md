# HTTP desync — yield gradient

| Fragment family | Proven findings | Bar crossings | Notes |
|---|---|---|---|
| Side-thread / cross-thread socket ownership (memcached logger.c) | B-1/C-1 (memcached) | 1 (I5) | Generalizes beyond HTTP: "who owns the client socket" — sample in every TCP server. |
| Duplicate-header resolution-order divergence | TE.TE lab solve | 1 (lab) | Opposite first/last-wins orders across a front-end/back-end pair. |
| Chunk-terminator + dangling geometry | labs 4, 5, 6 + admin bypass | 3 (labs) | Highest-yield desync weaponization family (absorption geometry). |
| Protocol-dispatch first-byte sniffing | structural kill (memcached) | 0 | Kills a family rather than producing findings — still high-value knowledge. |
| Obfuscation ladders (TE spelling variants) | 0 | 0 | All normalized identically by tested stacks — negative yield, keep 0.3×. |

## Gradient directive
- Sample side-thread socket-ownership and client-socket-handoff sites at ~3× across any TCP target.
- Sample parser resolution-order asymmetries at ~2× when front-end/back-end pairs exist.
- Sample obfuscation ladders at ~0.3× (calibrated negative).
