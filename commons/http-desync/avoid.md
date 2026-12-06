# HTTP desync — avoid field

- **Published desync-pack triggers vs hardened h1 front-ends** (nginx/Apache/HAProxy current): refuted as impact path — strict parsing + drain. Do not re-probe without a new front-end version or config.
- **HAProxy obs-fold × lenient-back-end desync**: refuted for HAProxy×{nginx, Apache, Node} — Apache unfolds (never framing), others agree on every lenient behavior. Requires a back-end that parses folded lines as *real headers* (lighttpd-legacy class; not verified — open-leads).
- **Redis multibulk/inline robustness family as impact path**: below the impact bar (per-connection, no amplification) — see ../redis/avoid.md.
- **Memcached cross-parser confusion**: structurally dead (sniff-once dispatch) — do not re-open on TCP path.
- **Lab-1 pattern (shape bias)**: complete-request smuggles with own CL dangle → routing lottery. Prefer minimal-prefix or dangling-header absorption geometry. (also in upstream skill's weaponization.md)
- **Verifier probe-shape artifacts**: audits must design probes within the discovered environment rules (ShellShock lesson: top-level externals kill; read-backs need builtins/$()) — an audit that violates the target's own discovered rules produces false refutations.
