# Research decision: minimize cost to an independently accepted solve

**Question:** Under fixed per-PE memory and endpoint-accuracy constraints, which
combination of row ownership, vector communication and checkpoint arithmetic
minimizes complete QEq solve cycles among the evaluated implementations?

The current evidence supports pursuing that question. It does not establish a new
solver algorithm. In the matched frame997/P2 host test, checkpoint-only Neumaier
matches all-Neumaier's 52 updates, 57 products and 559 logical SUMs; naive-all
caps at 200 updates and fails the offline residual and charge-error gates. This
is useful evidence for removing expensive arithmetic from ordinary Hp. It is
one development matrix with a conservative online policy, not a native speedup.
The separate owner-first stopping-policy control accepts ordinary arithmetic at
online `1e-6` with unchanged offline gates. Its different grouping prevents a
direct full-row comparison, but it rules out a general necessity claim.

## Novelty and publication threshold

Checkpoint-only compensation follows the established idea of inexpensive Krylov
iterations supported by more accurate residual information. The preserved
[research review](../../research_directions_v1.md) identifies reliable updates,
mixed-precision CG with residual replacement, reproducible PCG and conventional
QEq comparators. The [precision review](../../PRECISION_PRIOR_ART.md) additionally
covers accuracy-budgeted SpMV, precision selection and warm-started QEq. These are
local literature notes with stated access limits; this assessment did not conduct
a new literature search.

Keeping FP32 storage and using compensation differs operationally from changing
storage precision. That distinction alone is weak novelty. Neither Neumaier,
selective accurate checkpoints, exact allgather nor 1D/2D distribution is a new
contribution here. A possible systems contribution would be a **measured,
generalizable decision boundary** showing when ownership and communication costs
change the cheapest accuracy policy. A solver that compiles and accepts is an
implementation milestone. A paper result requires strong accepted baselines,
complete native cycle/memory evidence, held-out problems and an explained effect.

## Minimum next two scientific experiments

1. **Matched native accepted-cost comparison on the development problem.** After
   the one-H communication test and a full native solve pass, freeze one mapping,
   communication path, P2 recurrence, preconditioner, initial state and measurement
   envelope. Compare ordinary/ordinary with online thresholds `5e-7` and `1e-6`,
   ordinary-Hp/compensated-Hq at `5e-7`, and all-compensated at `5e-7`; reuse an
   existing run only if its complete conditions match. Keep offline residual and
   maximum-charge gates at `1e-6`, neutrality at `2^-24`, and all caps unchanged.
   Pay every product, collective, projection, rejected checkpoint and restart.
   Report measured solve cycles, memory and outcomes; disclose validation overhead
   and separate host/simulator latency. A cap is not a speedup denominator. If a
   cheaper ordinary policy passes, it becomes the baseline. This tests whether
   selective compensation improves accepted cost, rather than merely rescuing an
   unnecessarily strict online decision.

2. **Frozen held-out cold/warm comparison.** Freeze the winning policy before
   inspecting new outcomes. Compare it with the best accepted ordinary baseline
   on a short consecutive held-out frame window, from both cold starts and each
   method's own previously accepted charge/history. Charge startup, prediction,
   initialization and all rejected work to the method; use no reference-supplied
   warm start. Add at least one distinct matrix/system or clearly restrict the
   claim to this trajectory: adjacent frames and saved iterates are correlated,
   not independent problem diversity. Report every frame and aggregate cycles to
   accepted endpoints, including failures. Use cheap host qualification to avoid
   unsupported native cases, then a prospectively chosen native subset without
   selecting only favorable frames.

The existing reliable auxiliary QEq control is also an accepted competitor, with
more H products but fewer reductions in its retained host window. Its accurate
operator must receive the same improvements. Until it has matched native cost
evidence, our claim must remain “cheapest among these implementations,” not
“fastest QEq solver.” Do not repeat its already completed host comparison merely
to increase the experiment count.

**Decision rule:** continue toward a systems paper if the advantage survives the
best ordinary stopping policy and held-out warm starts, with a mechanism that
explains the cost crossover. If it disappears, retain the simpler baseline and
report the engineering result honestly. Algebraic residual/charge acceptance
does not establish improved forces, energy conservation or molecular dynamics.

Sources: [matched P2 results](RESULT.md), the preserved prospective
[protocol](PROTOCOL.md), [stopping sensitivity](../../stop_policy_sensitivity_v1/RESULT.md),
and the two literature reviews above. No new scientific run, native operation or
network access was performed for this decision note.
