# Accepted QEq results and the limits of acceleration claims

Technical report draft for review. **Not submission ready.** Author information,
venue, public licensing and redistribution permissions are intentionally unset.
This retrospective case study does not claim a new solver, verification theorem
or demonstrated full-size wafer-scale speedup.

## Abstract

A numerically accepted charge-equilibration calculation does not, by itself,
establish an acceleration claim. We examine this distinction in a preserved
Cerebras simulator research campaign and instrumented host studies. A complete
3000-row cold QEq solve passes fixed residual, charge-error and neutrality
criteria. However, its matched complete SDK control is absent, and the strongest
accurate SDK two-product control is faster than the custom operators. At small
scale, a replicated selective-arithmetic saving against accurate controls nearly
vanishes when an accepted ordinary-FP32 control is added. Reused approximate
inverse factors reduce host operator counts but fail the prescribed robust
timing gates, and the attempted native integrations fail memory linking. Finally,
represented-system error certificates strengthen numerical evidence without
establishing an economic advantage over validated direct-reference checking.
The artifact preserves positive and negative results and their measurement
boundaries. It supports a bounded engineering case study, not a generalized
performance or publication-readiness claim.

## Research question and scope

The question is whether an apparent QEq improvement survives three separate
requirements: the same numerical acceptance contract, a complete implementable
method, and the strongest applicable accepted control under a comparable cost
boundary. This is a retrospective organizing question, not a preregistered
hypothesis for the entire historical campaign. Individual later studies have
their own preserved prospective protocols and stopping rules.

We distinguish native simulator cycles from instrumented Python/SciPy method
time and from incremental host verification time. No physical WSE experiment
is included. CHO105 and water3000, including the short frame sequences used for
host reuse, were already exposed during development. Repeated observations are
not independent chemical systems or blind evaluation trajectories.

## Numerical and measurement contract

The fixed represented-system endpoint gates are projected relative residual
at most 1e-6, maximum charge error at most 1e-6, and scaled neutrality at most
2^-24. The online residual stopping threshold is 5e-7. Audit references are
distinct from candidate computation in the documented protocols. These gates
are preserved, not chosen after the results of the controls in this report.

The accepted water run uses 52 updates, five true-residual checks and 57 H
products. Its recorded 26,029,679-cycle common-root bracket includes cold setup
and solver work, but excludes the initial BOOT reduction and final broadcast
tail. Runtime orchestration is 54,461.874 seconds. Neither quantity can be
substituted for the other or described as complete physical-device latency.

The exact certificate studies concern the represented matrix and KKT solution,
under explicit arithmetic assumptions. They do not certify the physical charge
model, absent runtime matrix readback, or a molecular dynamics trajectory.

## Findings

### The full-size accepted solve is not a full-size speedup

The accurate SDK-derived parallel-Neumaier two-H control costs 715,586 cycles,
versus 792,997 for custom dense exchange and 887,739 for the custom sparse
control. Those operator results do not determine full-solve convergence or
cost. A matched complete accepted SDK solve remains missing. The specific
complete-image integration attempts failed linking, which is an engineering
constraint on those images rather than a lower bound ruling out all possible
implementations.

### A stronger arithmetic control changes the small-case interpretation

The selective CHO105 runs use 3,492,173 common-root cycles. Against the best
preserved accurate control, 3,708,288 cycles, the saving is 5.827891%. Adding the
accepted ordinary control at 3,492,203 cycles leaves a difference of only 30
cycles, or 0.000859%. Thus the accurate-only comparison does not establish a
meaningful selective-policy advantage over ordinary arithmetic in this case.

This is not a formal equivalence result or a causal decomposition of the 30
cycles. There is one ordinary run, two selective runs, and historical comparator
and ABI differences. Nor does one ordinary success establish ordinary-FP32
reliability across trajectories or chemical systems.

### Fewer operator products do not establish lower complete cost

All 360 water host endpoints and 288 CHO host endpoints pass their separate
audits. On the 20-frame water sequence, fixed-factor cubic initialization
reduces H products from 776 for Jacobi-cubic to 188, adding 296 factor products.
All three paired total costs are lower, but their gains remain below the
preregistered robust-benefit requirement and observed ranges overlap.

On the 16-frame CHO sequence, the same comparison reduces H products from 351
to 69 and adds 104 factor products. Its 64.3899% saving computed from the ratio
of medians is not the typical paired improvement: two of the three paired
observations are slower. The failed gate is retained. Subsecond instrumented
timings and substantial variation limit interpretation; the cause of that
variation has not been isolated.

The factor images attempted next fail native link-memory qualification. Data
storage estimates, source-code shrinkage and reduced host operation counts are
not proofs of linked-image fit or native acceleration.

### Stronger certificates improve evidence without establishing a cheaper method

Eight constructed vectors demonstrate that the residual and neutrality gates
alone need not imply the charge-error gate. They are algebraic diagnostic
inputs, not observed solver failures. All seven preserved native endpoints
remain accepted. Exact represented-system enclosures subsequently certify the
endpoint and stress decisions under the recorded arithmetic assumptions.

The fixed sparse sufficient certificate passes CHO105 but fails water3000;
an independently reconstructed row witnesses the latter failure. The dense
inverse certificate remains usable, but its water construction costs 18.74
host seconds in one observation and requires substantial dense storage.

With that common certificate already available, a matched three-repeat
incremental comparison gives water medians of 0.5808653 seconds for dense
validated-reference checking and 1.5101493 seconds for stationary FSAI checking.
All dense observations are below all correction observations on both systems;
all 135 recorded input classifications are correct. Common certificate
construction and audit, and the correction factor's construction, are excluded
from these timings. This comparison rules against an incremental-cost advantage
for the implemented correction checker in this regime, not against all
verification or correction methods.

## Relation to prior work

Approximate inverses for charge models, architecture-aware factor patterns,
WSE communication and code-memory models, and inverse-defect/correction-based
verification all have relevant prior work. The [source review](RELATED_WORK.md)
identifies primary references and access limits. None of those established
ingredients is presented here as a new invention. We have not reproduced every
external method or established an exhaustive novelty comparison.

The possible value of this case study is its traceable sequence of strong
controls and its separation of acceptance, feasibility and cost. Whether that
is a sufficiently differentiated scientific contribution requires external
review and additional evidence; artifact completeness alone cannot settle it.

## Reproducibility and threats to validity

The repository retains frozen sources, failed compiles, accepted endpoints,
timing observations, manifests and scoped auditors. The compact endpoint reader
does not require the SDK. Separate implementations recompute selected raw
arithmetic and decisions, but these remain same-author checks, not independent
external replication. Complete PCG/H recurrence replay and all runtime input
readbacks remain outside the demonstrated scope.

Selection after development, small numbers of timing repeats, unequal historical
ABI details, short exposed trajectories and nonuniform measurement boundaries
limit generalization. The cost of evidence generation is distinguished from
method time. Different repetitions and derived summaries of the same records
are not counted as independent datasets. Matrix and code redistribution rights
must be resolved before any public artifact release.

No end-to-end forces or candidate-driven MD trajectory is established by these
represented-system endpoints. No claim about physical WSE performance or a
universal failure of FSAI follows from this campaign.

## Conclusion and missing publication evidence

The campaign produced a numerically accepted full-size simulator solve and a
substantial auditable artifact. The stronger controls do not support the
intended generalized performance claim. The correct current outcome is neither
"nothing was obtained" nor "a publishable new solver was demonstrated."

A stronger future contribution would require a distinct prospective mechanism,
complete matched accepted controls, feasible implementations, and validation
on genuinely unexposed systems. A predictive cost-and-fit selector is one
unvalidated question, not an already obtained method. Its requirements and
refutation conditions appear in [the next-step decision](NEXT_STEP.md).
This draft is suitable for technical review of the evidence and gaps; it is
not yet represented as a submission-ready research paper.

## Evidence map

The [claim review](CLAIM_REVIEW.md) links every result family to its frozen
records. `check-v1/result.json` rechecks selected comparison arithmetic and
records twelve local source identities. `native-reuse-check-v1/result.json`
reconciles the full-size ledger, the two-H comparison and both reuse cost
ledgers, recording four additional identities. These checks do not independently
repeat all numerical audits or validate every sentence of this report. The
original protocols and audit limitations remain controlling.
