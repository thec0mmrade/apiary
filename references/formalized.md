# Apiary, formalized

Dec 7, 2026 · @Leland

Apiary is a decentralized, decaying, multi-agent Boltzmann-exploration bandit over attack-surface seams: arms are reweighted by recency-decayed yield, masked by closed-path aversion, and the arm set itself grows through a branching cascade. Everything below formalizes that one sentence. The repository states these mechanics in prose; the model here is a faithful formalization, not notation lifted from the repo.

## State: the commons as a typed field

Let S be the set of seams — regions of the attack surface or search space (a command, a parser path, a protocol state). The colony is searching an unknown landscape: f maps each seam to its true yield density, the expected number of exploitable findings per probe there. No agent ever observes f directly.

The commons at round t is a tuple of typed fields over S — the marks (verified facts), aversion (closed paths), gradient (yield weights), and landmarks (dated leads):

```latex
K_t = \bigl(\,\underbrace{m_t}_{\text{marks}},\ \underbrace{a_t}_{\text{aversion}},\ \underbrace{\tau_t}_{\text{gradient}},\ \underbrace{\ell_t}_{\text{landmarks}}\,\bigr), \qquad f : S \to \mathbb{R}_{\ge 0}\ \text{unknown.}
```

## Dynamics: reinforcement and decay

The gradient field is the colony's recency-weighted estimate of f, updated by deposits and eroded by evaporation with rate 0 < ρ < 1. F\_t(s) are the proven findings targeting seam s this round and r(h) their yield weight:

```latex
\tau_{t+1}(s) = \underbrace{(1-\rho)\,\tau_t(s)}_{\text{decay}} \;+\; \underbrace{\sum_{h \in F_t(s)} r(h)}_{\text{reinforcement}}
```

Aversion accumulates the same way over closed paths C\_t(s), each with a kill reason of weight κ(h):

```latex
a_{t+1}(s) = (1-\rho_a)\,a_t(s) + \sum_{h \in C_t(s)} \kappa(h)
```

The decay term is the self-correction mechanism, not housekeeping. A seam yielding at a steady rate Δ converges to a finite equilibrium; a seam that stops paying out is forgotten geometrically:

```latex
\tau^{*} = \frac{\Delta}{\rho}, \qquad\qquad \tau_t(s) = \tau_0\,(1-\rho)^{t} \xrightarrow[t\to\infty]{} 0
```

This is exactly why a stale trace is superseded and an over-broad aversion mark erodes until the explorer re-enters the territory it had walled off.

## Ideation: masked Boltzmann sampling

A hypothesis targeting seam s is drawn with the ant-colony transition rule, gated by inherited aversion. Here η(s) is the micro-inspiration heuristic (the novelty of the corpus fragment), and the exponents α and β trade exploitation of known yield against fresh inspiration:

```latex
P_t(s) = \frac{\tau_t(s)^{\alpha}\,\eta(s)^{\beta}\,\mathbb{1}\!\left[\,a_t(s) < \theta\,\right]}{\displaystyle\sum_{s' \in S} \tau_t(s')^{\alpha}\,\eta(s')^{\beta}\,\mathbb{1}\!\left[\,a_t(s') < \theta\,\right]}
```

The indicator is the rule-out list: a closed path gets zero sampling mass. So the effective search space is only the un-walled region, which shrinks as knowledge accrues — this is the eliminated rediscovery tax, stated as a set:

```latex
S_{\text{eff}}(t) = S \setminus \operatorname{supp}(a_t), \qquad \lvert S_{\text{eff}}(t) \rvert \ \text{non-increasing (modulo decay reopening).}
```

## Evaluation: the primitive is a hypothesis test

The evaluation primitive is an observable O\_s with a deterministic decision rule. Over a batch of n hypotheses with true-positive rate p, false-positive rate q, and base rate π of real effects, precision is:

```latex
\operatorname{precision} = \frac{\pi\,p}{\pi\,p + (1-\pi)\,q}
```

As n grows, true findings scale as nπp and false ones as n(1−π)q, so signal survives only when the false-positive rate is driven below the base rate:

```latex
\underbrace{n\,\pi\,p}_{\text{true}} \ \text{vs.}\ \underbrace{n\,(1-\pi)\,q}_{\text{false}} \qquad\Longrightarrow\qquad q \ll \pi \ \text{required.}
```

That single inequality is the whole argument for designing the primitive first: maximize its discriminability and push q toward zero with deterministic validation before spending one ideation cycle, or at research scale the noise floor buries every real finding.

## Weaponization: thresholding against the bar

A proven hypothesis is scored by the best impact any scenario achieves, and counts as a finding only when that impact crosses a bar B drawn from the enumerated impact classes (I1 authorization breach, I2 information disclosure, I3 memory corruption or crash, I4 persistent resource exhaustion, I5 cross-principal integrity):

```latex
X(h) = \max_{\sigma \in \text{scenarios}} \operatorname{sev}(\sigma), \qquad \text{finding} \iff X(h) \ge B,\ \ \text{class} \in \{I_1,\dots,I_5\}
```

The scenario table computes this maximum before any probing. A candidate whose best achievable severity already falls short of the bar is parked with zero probe budget spent:

```latex
\max_{\sigma} \operatorname{sev}(\sigma) < B \;\Longrightarrow\; \text{park (no probe budget spent).}
```

## Cascade: a multi-type branching process

This is where productivity lives. Let M be the mean offspring matrix: M\_ij is the expected number of new type-j hypotheses spawned by a type-i finding, through the two interrogations (detect-elsewhere, and does-the-origin-enable-other-attacks). The expected cumulative discoveries seeded by one finding is a Neumann series governed by the spectral radius of M:

```latex
\sum_{k \ge 0} M^{k} = (I - M)^{-1} \quad\text{if } \rho(M) < 1; \qquad \text{sustained / explosive if } \rho(M) \ge 1
```

So "the cascade is where the biggest discoveries come from" is the statement that the process is supercritical, ρ(M) > 1. The human-in-the-loop leverage point — pushing past the attack class, you're not thinking big enough — is exactly an intervention that raises the entries of M and lifts its spectral radius above criticality:

```latex
\text{human cascade:}\quad M \to M', \ \ M'_{ij} \ge M_{ij} \;\Longrightarrow\; \rho(M') \ge \rho(M).
```

## Fan-out: superposition over a partition

With N foragers on disjoint supports, the surface is partitioned and deposits merge linearly because no two foragers write to the same seam. Each increment is supported only on its own slice:

```latex
S = \bigsqcup_{i=1}^{N} S_i, \qquad \tau_{t+1}(s) = (1-\rho)\,\tau_t(s) + \sum_{i=1}^{N} \Delta\tau_i(s), \qquad \operatorname{supp}\Delta\tau_i \subseteq S_i
```

The mandatory explorer forager is assigned the unmarked territory — the support where the field is still near zero — which guarantees coverage of the complement of the marked set and prevents premature convergence onto already-exploited seams:

```latex
S_{\text{exp}} \subseteq \{\, s \in S : \tau_t(s) \approx 0 \,\}.
```

## The loop, and why the core is empty

One round of the skill is the composed operator on the knowledge state, with decay folded into the deposit step:

```latex
K_{t+1} = \Phi(K_t), \qquad \Phi = \mathrm{Deposit} \circ \mathrm{Cascade} \circ \mathrm{Weaponize} \circ \mathrm{Evaluate} \circ \mathrm{Ideate}
```

No agent ever evaluates f or holds K as a controller; each forager reads and writes only its own neighbourhood. Yet the sampling distribution P\_t concentrates mass on the highest-yield seams through purely local deposits — decentralized stochastic gradient ascent on an objective nobody computes:

```latex
P_t \ \xrightarrow[\ t \ ]{}\ \text{mass on } \arg\max_{s} f(s), \qquad \text{with no agent evaluating } f \text{ or holding } K.
```

That emergent optimization-without-a-coordinator is the empty centre of the honeycomb mark: coordination with no messages passing between the agents, only traces left in and read from the shared field.
