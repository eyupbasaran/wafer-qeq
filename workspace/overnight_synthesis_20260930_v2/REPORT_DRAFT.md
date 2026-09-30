# Accepted QEq solves, complete host costs, and the remaining native gap

Technical report draft, evidence through 30 September 2026 04:38 UTC.
**For scientific review, not represented as submission ready.** This revision
supersedes the narrative synthesis, not any frozen experiment or earlier result.
Author list, venue and public redistribution permissions remain unset.

## Summary

The research produced more than a collection of failed acceleration attempts.
A complete 3000-row cold Cerebras simulator solve is numerically accepted;
host factor reuse substantially reduces operator counts; and an exact,
setup-inclusive construction optimization now gives repeat-consistent savings
against matched Jacobi and a specified standard MINRES control on two exposed
sequences. The strongest defensible new result is the **host total-cost finding**.

That finding is not yet a new-method or wafer-scale acceleration contribution.
Native factor images fail the attempted memory qualification; the strongest
accurate SDK two-product control remains faster than the custom operators;
and no matched complete native FSAI comparison or unseen evaluation exists.
The evidence supports an auditable systems case study and a concrete next
research question, not a guaranteed publishable paper.

## 1. The question is accepted total cost, not just iteration count

For a represented symmetric QEq matrix H and electronegativity vector chi, the
charge vector q is constrained by sum(q)=0. A candidate must meet three fixed
endpoint requirements: projected relative residual<=1e-6, maximum absolute
charge error<=1e-6, and scaled neutrality<=2^-24. The online residual threshold
is5e-7. References are separate from the candidate computation in the protocols.
All results below retain these numerical gates and their original limitations.

We separate simulator cycles, instrumented host method seconds, and incremental
verification seconds. These are different measurements. H products of different
precision, factor products and iterations are not interchangeable units of cost.
The study's overall organizing question is retrospective; the later experiments
have separately frozen prospective protocols. All short host sequences were
already exposed during development, not blind validation data.

## 2. The accepted native result has a deliberately limited claim

The frozen ABI27 dense-exchange cold solve uses52 updates,5 true-residual checks
and57 H products. Its residual3.675046815e-7, charge error3.960198853e-7 and
scaled neutrality5.884727708e-10 pass. The26,029,679-cycle common-root bracket
includes cold setup and solver work but excludes the initial BOOT reduction
and final broadcast tail. Runtime orchestration is54,461.874 seconds; it is
not a measured13-hour run or physical-device latency.

The accurate SDK-derived parallel-Neumaier two-H control takes715,586 cycles,
versus792,997 custom dense and887,739 custom sparse. These measurements favor
the SDK control but cannot determine matched complete-solve cost. Such a
full-size comparison remains absent. No physical WSE experiment is claimed.

At CHO105, selective arithmetic's3,492,173 cycles saves5.827891% against the
best preserved accurate control's3,708,288. An accepted ordinary-FP32 control
takes3,492,203 cycles, leaving only30 cycles or0.000859%. Thus the accurate-only
comparison does not demonstrate a meaningful selective-policy benefit over
ordinary arithmetic for this case. One ordinary run does not establish general
ordinary-FP32 reliability. Historical ABI/count limitations are retained.

## 3. Host reuse first reduced work without passing total-cost gates

The original E1/E2 experiments accepted360 water and288 CHO endpoints. Fixed
FSAI with cubic initialization changes the20-frame water sequence from776 H
products to188 H plus296 G/GT products. On16 CHO frames,351 H becomes69 H
plus104 G/GT products. These are useful operation reductions, not speedups.

The original water total-cost gain is below the preregistered10% requirement
and repeat ranges overlap. CHO is slower in two of three paired observations,
despite a favorable ratio of medians. Those historical failed gates remain
unchanged. A later complete disjoint cost reconciliation identifies extra
non-solve work absorbing81.74–84.87% of water's solve savings, predominantly
factor construction. The physical cause of CHO timing variation is unrecorded.

## 4. An exact construction change recovers measured host benefit

The implementation change replaces repeated CSR local submatrix slicing with
one paid dense FP64 copy and indexed gathers. Local Cholesky/solve arithmetic,
factor pattern, normalization and acceptance remain unchanged. All36 real-frame
qualification factors are byte-identical; the new campaign's324 endpoint traces
match their accepted counterparts. There is no new FSAI mathematical method.

The dense temporary is72MB for Water3000 and88,200 bytes for CHO105. Its
allocation, fill and release are included in factor construction. This O(N^2)
host-memory tradeoff is not evidence of native PE fit or large-N scalability.

The following comparisons each use three paired repeats and all sequence
frames. Every row compares clocks from the same campaign only.

| Campaign | Sequence | Dense-FSAI median seconds | Control median seconds | Reduction of medians | Registered gate |
|---|---|---:|---:|---:|---|
| Exact construction | Water3000 | 3.129921 | Jacobi 3.675167 | 14.84% | Pass |
| Exact construction | CHO105 | 0.072360 | Jacobi 0.081439 | 11.15% | Pass |
| Standard MINRES control | Water3000 | 3.104319 | MINRES 3.927320 | 20.96% | Pass |
| Standard MINRES control | CHO105 | 0.073272 | MINRES 0.086434 | 15.23% | Pass |

The gate requires all paired candidate totals smaller, separated observed
ranges, and>=10% reduction of medians. Three repeats are not a confidence
interval. Against original fixed FSAI in the construction campaign, water's
7.56% fails the10% condition; CHO's10.11% passes. No negative comparison is
replaced by the positive Jacobi result.

The separate MINRES campaign accepts216/216 endpoints. It uses the represented
H/chi promoted to FP64, a symmetric-indefinite KKT system, positive diagonal
preconditioning, SciPy1.17.1, rtol1e-10 and maxiter200. Both arms have cold first
frames and their own accepted-history cubic predictors. Actual acceptance uses
the same FP32 output projection and Kahan online gate, not SciPy's info flag.
MINRES checks initially, every16 iterations and on return. All setup is charged.

This is one conventional control, **not the strongest possible CPU solver**.
Different recurrence, precision, scaling, tolerance, checkpoint scheduling and
trace richness remain relevant implementation differences. No tolerance or
preconditioner sweep was performed. The result supports this measured host
pipeline, not intrinsic algorithmic optimality or production throughput.

## 5. Verification strengthens the artifact, not the performance claim

The represented-system studies construct eight vectors that pass residual and
neutrality while failing charge error. They are diagnostic inputs, not actual
solver failures; seven preserved native endpoints remain accepted. Exact
represented-system certificates strengthen those classifications but do not
validate physical model accuracy, missing runtime readbacks or closed-loop MD.

A sparse sufficient certificate passes CHO and fails water; that failure is
not a proof that H is indefinite. The dense inverse certificate is usable but
costs18.74 host seconds in one construction observation. With that certificate
already available, incremental water checking medians are0.5808653 seconds for
dense validated-reference checking and1.5101493 for stationary FSAI correction.
All135 classifications are correct. These timings exclude common certificate
cost and correction-factor construction; they are not full solver benchmarks.

Subsequent saved-host recurrence replay recomputes216 repeat0 trajectories
bitwise and matches432 further traces. The new dense-construction arm transfers
that same-arithmetic evidence through exact arrays, not through a new native
replay. The MINRES auditor checks original equations, saved checkpoint gate
arithmetic and history provenance, but does not replay all library recurrence
products. These are separate local implementations by the same research effort,
not independent external replication. Native input/readback gaps remain.

## 6. The paper-shaped contribution and its refutation tests

A defensible framing is: **acceptance-aware total-cost engineering for recycled
QEq factors, with exact construction equivalence and explicit native-fit limits**.
The present empirical value is a traceable transition from operation-count
improvement, through failed timing gates, to a measured exact-construction
improvement that survives a fixed library control. It is not enough to rename
established approximate-inverse or verification ingredients as novel.

The next consequential question is whether a prospectively frozen cost/memory
policy can predict which implementation is useful on unseen sequences. The
current measurements do not train or validate such a policy. A credible study
would need independently chosen unseen systems, frozen gates and tuning budgets,
paid setup/reuse in standard CPU controls, and a memory/time scaling envelope.
If it claims native benefit, it additionally needs a linked implementation and
matched accepted complete native solves. If it cannot provide these, the paper
must stay explicitly host-only and justify its contribution against prior work.

Failure conditions should be specified before new results: numerical rejection,
non-amortized factor cost, lack of benefit versus the registered controls,
memory-budget failure, or failed holdout prediction must remain visible. No
such future campaign is launched or authorized by this draft. The05:00 UTC /
08:00 Istanbul research-window end is unchanged.

## 7. Evidence, custody and remaining publication gaps

The repository retains every older branch, failed native compile, numerical
endpoint, source freeze and scoped audit. New scientific arrays are in small
incremental private Releases rather than large ordinary Git blobs. Member hashes
and cost-ledger checks run without the SDK; full numerical reproduction requires
the separately named earlier input/reference archives. A Git clone alone is not
the complete binary artifact. Private custody does not clear redistribution rights.

The remaining requirements are material: unseen evaluation, stronger/equal-budget
CPU controls, scalable memory behavior, external replication, resolved licensing,
and a differentiated contribution supported by a sufficiently broad prior-art
comparison. The current draft is useful for review of the evidence and gaps,
but the publishable-output goal is **not certified complete**.

### Reading map

- [Earlier synthesis and historical claims](../literature_claim_audit_20260930_v1/TECHNICAL_REPORT_DRAFT.md)
- [Bounded primary-source review](../literature_claim_audit_20260930_v1/RELATED_WORK.md)
- [Complete host cost diagnosis](../host_cost_diagnostic_20260930_v1/RESULT.md)
- [Exact dense-gather results and all repeats](../fsai_dense_gather_20260930_v1/RESULT.md)
- [MINRES results, comparison limitations and all repeats](../standard_minres_control_20260930_v1/RESULT.md)
- [MINRES prospective protocol](../standard_minres_control_20260930_v1/PROTOCOL.md)
- [Saved-host dependency restoration](../host_recurrence_dependencies_20260930_v1/README.md)

The companion `verify_synthesis.py` checks the new displayed median table against
the two preserved numerical audits and validates local reading-map destinations.
It does not certify every historical sentence, novelty, external replication or
publication acceptance.
