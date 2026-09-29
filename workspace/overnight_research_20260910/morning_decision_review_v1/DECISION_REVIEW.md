# Research decision after the overnight baseline work

Evidence cutoff: 10 September 2026, 02:50 UTC. Internal independent decision review; local evidence only. The paid row-to-native-input transpose operation is active and its result is **pending** in this review. No new experiment or literature search was performed.

## Decision

Continue QEq as a bounded application and solver-feasibility project. Withdraw the current case for a new selective-halo/overlap method. Establish the competent native two-dimensional baseline and an implementable, matched-accuracy solver contract before investing in more custom communication.

We have made substantial progress in correctness, measurement and identifying weak assumptions. We do not yet have a demonstrated new method, a full-device-solver speedup or evidence sufficient for a strong paper. A comparison of established formulations could become a useful application study; publication-level novelty is still unproven.

The strongest next **falsifiable feasibility question** is:

> With a competent resident two-dimensional SpMV and a common row-owned interface, does a direct charge-constrained solver reach the same true charge accuracy with lower total cost than conventional dual PCG after paying for constraint maintenance, reductions, residual certification, preconditioning and setup?

This question follows from actual findings. It is more specific than asking whether Cerebras accelerates SpMV. Projected CG, dual PCG, block Jacobi, residual replacement and two-dimensional partitioning are established techniques. Comparing or combining them does not by itself establish a new contribution.

## What the evidence currently supports

| Evidence | Supported conclusion | Limit that changes interpretation |
|---|---|---|
| Native principal192 resident scalar kernel:27,490 cycles on all four numerical calls; exact-bound and repeated-output checks pass. [E1] | A competent SDK-derived native implementation now works and has a qualified causal timing boundary. | Native input was prepositioned.168 scalar values per call still need input redistribution for the canonical row interface. This is an adapted WSE3 implementation with a disclosed row-scratch correction, not untouched stock SDK. |
| Custom principal192 scalar control:164,859 first numerical cycles, then161,770; profile derivative162,926 in the three repeated calls. [E2] | The current checked custom implementation is expensive enough that further optimization needs a baseline-based justification. | These are separately compiled kernels. Custom validation/control differs, and the native input-layout tax is not yet paid in E1. No full-solver ratio follows. |
| Custom profile root windows include28,679 and33,000-cycle early stages; local arithmetic intervals max797 and remote-plus-combine max11,364. [E2] | The checked communication schedule, callbacks, reset and synchronization deserve attention beyond arithmetic. | Stage windows include several activities. Per-PE arithmetic clocks cannot be subtracted from root time to announce a communication percentage. |
| Exact full-water custom build:1,000 compute images, static ends42,592–43,056B; runtime stopped at its fixed bound with no numerical output. [E3] | The implemented full-source kernel compiled and passed its stored-image bounds check. | A roughly910-second bounded runtime produced no captured result. No full-water correctness, throughput, stack-fit or deadlock conclusion is established. Principal192 is a submatrix, not a full-water substitute. |
| Saved three-row strength control:38 versus40 primary updates for identity;477,869 versus548,660 unique halos;181,796 versus236,136 packets. [E4] | A conventional grouping improves both iteration count and aggregate communication proxies on this source frame. | The primary iteration reduction is only5%. These are FP64 host trajectories and structural counts, not device latency. The primary gate is a numerical oracle, not a deployable stopping rule or chemical criterion. |
| Two METIS CUT outputs violate exact-three cardinality; VOL seed0 times out; three prescribed cases remain unrun. [E5] | The attempted standard-partition screen is incomplete. | This is missing baseline evidence, not a defeat of graph/volume partitioning and not evidence favoring our method. |
| Direct and dual naive FP32 controls reach false recursive stopping points; standard checkpoint repairs pass the selected1e-6 projected numerical gate but fail1e-8 within500 updates. [E6] | True-error and neutrality checks are essential to the solver comparison. Standard numerical repairs are useful baseline work. | The repairs include FP64 host certification; some feed the high-precision residual back. They are not qualified resident FP32 methods, and equal stationarity targets do not imply equal maximum charge errors. |

No-op subtraction is used nowhere in these conclusions. The native27,490/custom161,770 difference is not reported as a solver-ready speedup. The pending integrated transpose audit may strengthen the kernel comparison or reveal a new failure; neither outcome should be assumed in advance.

## The instructors' criticisms: resolved and remaining

| Criticism or request | Current status | What remains necessary |
|---|---|---|
| Show exactly which rows, vector values and matrix entries a PE owns. | Resolved for the current custom row-owned and native2D component contracts. Source-qualified fixtures, all-PE readbacks and explicit row/native mappings exist. | Carry this clarity into one concise supervisor report; distinguish principal192 from fullwater3000 and show input conversion explicitly. |
| Explain which PEs communicate and what they send. | Resolved structurally; tiny/generic transport and scalar principal192 paths are checked. Native trains and custom packet fields are explicit. | Larger completed runs, physical network traces or contention validation are still absent. |
| Compare against SDK SpMV and inspect what it actually does. | Largely resolved for the adapted principal192 component: native code, framing correction, repeated correctness and resident timing are qualified. | Paid input redistribution, full-source scale and a complete native-based solver remain open. Do not call this an untouched-stock-SDK benchmark. |
| Test reordering/partitioning rather than assume geometric mapping helps. | Partly resolved: identity, Morton and conventional strength controls have exact counts and matched host accuracy trajectories. | Standard graph-volume/weighted baselines remain incomplete; larger rows-per-owner and other systems remain open. |
| Profile the whole CG/QEq loop, not just SpMV. | **Incomplete.** A scalar kernel and its protocol stages are profiled. | Measure solver reductions, vector updates, preconditioner, stopping/certification, reconstruction and setup in one coherent resident contract. CPU operation counts are not those timings. |
| Determine whether this is chemistry-driven research or generic SpMV tuning. | The question is clearer; it is not yet answered empirically. | A justified charge/force/energy tolerance, trajectories or independent source systems, and a formulation-level contribution are required for a chemistry-specific claim. An isolated SpMV result remains a sparse-linear-algebra result with a QEq workload. |
| Look seriously at prior work. | The project has identified competent conventional methods and a native implementation baseline. | A focused final novelty comparison is needed only after a concrete surviving method/question exists. Established methods cannot be relabeled as new. |

The instructor was right that one-atom-per-PE neighborhood communication is not enough to justify the research. They were also right that full-loop profiling and a competent partition/baseline comparison should precede a claim of improvement. Their criticism does not show that QEq is an uninteresting application; it shows that the original evidence was insufficient to distinguish application difficulty, poor implementation choices and a genuinely missing method.

## Granularity explains an important limitation

Three rows per PE was chosen for implementation headroom, not chemistry. The original globally padded ELL/full-gather/trace backend was unsuitable for direct water3000 scaling. The proposed compact model leaves substantially more implementation budget at three rows. Six rows is not universally impossible: its owner-specialized data budgets leave15,932–21,256B for the remaining implementation, depending on ordering. Twelve rows exceeds the declared data budget for identity/strength and leaves only3,696B for Morton. These are model-level screens; they do not certify a future compiler's code, stack or library state. [E7]

For the exact source graph,3,000 vertices and628,433 undirected off-diagonal edges are divided among1,000 exact triples. A triple can contain at most3 internal undirected edges, so at least625,433 edges cross owners. At least99.522622% of directed off-diagonal dependencies therefore require a value not initially owned locally. This elementary capacity bound is specific to exact-three ownership and this graph. Replication, larger blocks or a different decomposition change the premise. [E8]

That bound does **not** make reordering useless. Reuse across the three local rows can reduce unique subscriptions substantially even when the remote-coefficient fraction barely changes. In E4, identity versus strength changes remote coefficients from1,251,392 to1,250,876, only516 entries, while unique halo inputs fall by70,791. This explains why edge-cut percentages and unique-input volume answer different questions.

The full-water traffic model further warns against using a complete global gather as the main baseline: modeled numerical-value hops favor the native2D decomposition by about7.03 after including the payload cost of its required input permutation. This excludes unlike metadata/control costs and does not predict measured cycles. The traffic model's original identity placement differs from E4's common centroid-Morton placement; their hop counts must not be spliced into one ratio. [E9]

## Motivations and claims to withdraw now

1. **“Selective neighbor exchange should be faster because QEq is sparse.”** Sparse subscriptions can still produce more traffic and synchronization than a standard2D decomposition with reuse. No current device evidence supports an inherent selective-halo advantage.
2. **“Identity versus Morton reveals a tradeoff that requires our new convergence-aware overlap policy.”** The saved conventional strength-r3 control improves iteration count, aggregate halo, packet count and modeled hop count together. The original aggregate conflict is no longer a defensible motivation. Worst-owner storage and true end-to-end latency remain separate, unmeasured decisions; they cannot rescue the old claim by implication.
3. **“Fewer scalar H products proves faster QEq.”** Paired dual execution, projection/preconditioner reductions, numerical repair and certification can change cost materially. E6's successful repairs add dozens of literal scalar reductions and extra H applications; host literal reductions are not automatically network phases.
4. **“The residual target is the accuracy target.”** The exact-source dual screen showed differing charge errors at the same auxiliary tolerance; naive FP32 controls stopped recursively while missing true targets. Neutrality alone also does not certify the charges. [E6,E10]
5. **“Three rows per owner is an application requirement” or “six rows cannot fit.”** Both statements are false generalizations of a particular implementation budget. [E7]
6. **“METIS failed, so custom mapping is justified.”** Two ineligible label arrays and an interrupted VOL call do not constitute a completed standard-method comparison. [E5]
7. **“A successful new backend/bug isolation is itself a publishable result.”** These are valuable engineering foundations and evidence of careful work. A reproducible two-PE framing isolation supports a disclosed workaround; it does not establish a general SDK defect or a new sparse-solver contribution.

## Minimum next test, before another implementation campaign

**Gate0: finish the paid-interface audit.** Check all six calls, immutable row inputs,168 moved values, both28/28 phase receipts, native x/y, exact numerical gates, timestamps, task-dispatch state and stored images. On failure, preserve it and diagnose that gate. On success, compare the full observed row-interface intervals with the existing custom component. Do not remove reset/validation costs after seeing the result.

**Gate1: freeze a usable accuracy contract.** For numerical development, distinguish represented H32 accuracy from source H64 quantization and use one common true-stationarity, charge-error and neutrality contract. The saved same-H64 charge oracle and existing FP32 roundoff-scaled neutrality screen are different contracts; do not mix them silently. Obtain supervisor agreement before calling any threshold chemically sufficient. A high-accuracy reference may check an experiment afterward; it must not quietly decide an allegedly resident solver's stopping point for free.

**Gate2: perform a small fixed numerical falsification.** Compare one competent dual-PCG baseline and one direct constrained baseline using the same represented operator, zero start and Jacobi first. Specify their conventional stabilization and a device-implementable stopping/certification policy before testing. Use one development source matrix and at least one source-qualified held-out system/frame, with no post hoc checkpoint/tolerance search. Include all failed cases. If no currently available held-out source exists, report the study as single-instance feasibility and stop any generalization. Add the ordinary strength-r3 control only after the formulation comparison is valid; no new overlap or partitioner is needed to answer this first question.

The minimal CPU screen is a cheap numerical gate, not a device result. Its output should be exact counts of scalar/paired H work, actual scalar-reduction groups, preconditioner actions, correction products, restarts and any host data/precision dependency. A design still requiring FP64 host H products should either count their complete transfers and execution or be labeled host-assisted. It must not be priced with a scalar FP32 kernel alone.

**Gate3: only then price the surviving contracts.** First implement a bounded fixed iteration block with the actual common reductions/vector work and measured row-interface H on the already-qualified size. This tests causal cost and resource fit. A full accuracy-stopped resident solve is the subsequent gate, and it is required to answer the instructor's full-loop question. Principal submatrices can qualify implementation mechanics; they cannot stand in for a trajectory or fullsource3000 convergence/performance.

This order minimizes wasted work: accuracy failure can reject an expensive implementation before another communication campaign, and a conventional baseline can reject an unnecessary new-method proposal.

## Stop criteria and what would make this research

The following are proposed prospective decision rules, not statistical significance claims:

- Stop the custom transport as the lead optimization direction if the paid native row-interface component is clearly faster and no measured full-solver bottleneck specifically favors custom ownership. Keep the custom code as a correctness/ablation control. A close result instead calls for an overhead-matched ablation, not immediate architectural conclusions.
- Stop a direct-formulation performance claim if its apparent H-work advantage disappears after the implementable stabilization/certification contract, or it misses the same true charge gate. Do not keep loosening accuracy to recover the advantage.
- Stop selective overlap work while a simple no-overlap control removes its stated tradeoff, or while the competent standard-partition comparison is unresolved.
- Stop full-water timing escalation if simulator upload/run cost exceeds the approved experimental budget. Separate compiled-memory evidence from unfinished execution. Use bounded mechanics tests and better instrumentation; do not present incomplete output as a performance sample.
- Do not describe a one-frame conventional-method ranking as publication-ready, even if the winner is much faster than our old code.

A substantive research contribution would require a surviving mechanism beyond baseline assembly. One candidate is a **resource- and accuracy-aware cost model that correctly predicts when direct versus dual formulations win**, using measurable matrix/constraint properties and actual reduction/certification costs, with a deployment rule fixed on development data. It must beat a fixed competent default on held-out source systems, including the costs of obtaining its features and any extra setup. If one conventional choice simply wins everywhere tested, the selector has no demonstrated value; the result is a baseline/application finding. Calling an exhaustive outcome-based choice an “adaptive method” would not solve this problem.

An alternative contribution would be a new, justified resident certification or synchronization method that preserves a stated charge-accuracy guarantee while reducing actual cost relative to established stable implementations. At present we have neither that method nor its guarantee. Residual replacement or block Jacobi alone is not such a contribution.

For a simulator-only paper, external evidence means independent workload diversity, source-faithful chemistry and accuracy criteria, reproducible calibrated simulation/resource methodology, competent software baselines and explicit hardware-validation limits. Physical WSE measurements cannot be inferred. A claim centered on physical energy, realized hardware scaling or deployment performance must wait for hardware evidence. Venue acceptance cannot be honestly estimated from the current incomplete full-solver record.

## Assessment and evidence

**Share with caveats** as a progress/decision note. **Not ready** as a paper-result claim or a statement that end-to-end profiling is finished. Confidence is high in the recorded local findings and in withdrawing the weak motivations; confidence is limited in the proposed formulation winner because its accuracy-qualified resident comparison does not yet exist. There are no figures in this review; tables deliberately keep cycles, host work and structural traffic separate.

Evidence paths below are relative to `overnight_research_20260910` unless stated otherwise. Primary numerical and custody audit records were inspected locally; no prior adverse record was modified.

- **E1:** `native192_timing_v1/review/actual-v1/{ACTUAL_REVIEW.md,evidence/result.json}`; result SHA-256 `4a0ba607107dea6d1f49175e7e90ce059ee075b1548bf6cc5604c934e2bda2d5`.
- **E2:** `scalar_phase_profile_v1/review/actual-v2/{README.md,evidence/result.json}`; result hash verified `9cf4434cf0329f354a9200b8666abbf8ba4e74b23d1435001f4ef61176a08a2a`. Original control results are retained in `scalar_custom_timing_v2/review/actual-v1`.
- **E3:** `water_spmv_v1/review/compile-recovery-audit-v4/result.json`: explicit scientific status FAIL_RUNTIME and numerical-validation UNAVAILABLE_NO_CAPTURED_DEVICE_OUTPUT, with1,000-image static evidence.
- **E4:** `saved_control_accuracy_screen_v1/review/actual-audit-v1/{README.md,result.json}`; result hash verified `8b76b91b9e2fc141b2bbb77c8a5d0e49d04fe25bc3ca1ef4ffd210d611aba0ef`. Four trajectories,219 updates and223 independently checked checkpoints; shared standard-partition completion flag false.
- **E5:** `standard_partition_screen_v2/review/actual-partial-audit-v1/{README.md,result.json}`; result hash verified `1eb5b6697b1668e90cd4124af70f3f0385950e2cff3142961532387bf15243f2`.
- **E6:** `fp32_projected_stability_v1/REPORT.md`, `fp32_dual_control_v1/REPORT.md`, `fp32_projected_stabilization_v1/REPORT.md` and corresponding `review-v1/result.json` saved-trace audits. The last audit reports2,350 updates/261 checkpoints and four target passes/four false candidates/four caps.
- **E7:** workspace `water3000_memory_feasibility_20260909/v1/STATUS.md` and its referenced model/recheck evidence. This is the original prospective sizing record; later compiled-kernel results are distinguished in E3.
- **E8:** `standard_partition_screen_v2/review/EXACT_THREE_GRANULARITY.md` and `standard_partition_screen_v1/review/graph-source-audit-v1/result.json`:1,256,866 directed off-diagonal coordinates and628,433 undirected edges.
- **E9:** `TRAFFIC_MODEL.md`: identical H32 comparison with declared routing assumptions and separate metadata/control units; not an observed trace or timing result.
- **E10:** `exact_source_solver_screen_v1/{REPORT.md,review/ACCURACY_COMPARABILITY.md}`: source reconciliation,36 scalar cases, unequal charge errors at shared auxiliary tolerance and distinct source/native stopping definitions.
- **Pending, not evidence of success:** `native192_rowowned_timing_v1/PLAN.md`, `SOURCE_REVIEW.md` and the parent-launched package126622B, SHA-256 `f62a53391d4c540c811d54df3e4f660298c588c3434e5f2f42c124081dec7e79`.

The validation skill guided the separation of measured results, proxy metrics, missing experiments and recommendations.
