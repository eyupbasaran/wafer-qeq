# E2 independent release and conclusion review

Prepared 29 September 2026 after candidate, reference, audit and summary processes were known terminated. This is a read-only release review of saved evidence; no solver, factor construction, reference solve, simulator, compilation, remote operation or rerun was executed. Only this new, non-frozen review file was authored. Data-validation criteria were used to separate correctness, accounting, timing and decision claims.

## Verdict

**Share with caveats within the completed CHO105 host-screen scope.** Numerical transfer and saved-action audit pass. The preregistered practical host-benefit gate fails. Native performance remains **UNRESOLVED**.

An unqualified `GO_TO_COMPILE_REVIEW` is not supported by the strong-host-benefit row of the frozen decision matrix. Its separate host-gate-FAIL row permits **at most a conditional review of a new bounded implementation/compile proposal**, provided the native dossier resolves a concrete, narrow transport/lifetime hypothesis and identifies fresh admission checks. That is a next-step proposal, not a successful host gate, native fit, runtime authorization or publication result. If one overall scientific-performance status is required, use `UNRESOLVED`; retain numerical PASS and host-gate FAIL separately.

The useful new information is substantial but narrower than a speedup claim: a fixed frame-0 FSAI factor reused across this 16-frame CHO trajectory, with cubic history from each arm's own online outputs, yielded accepted endpoints using many fewer H products and scalar reductions. Its added factor actions and setup cost have not been qualified in native code.

## Evidence and custody

All paths below are relative to `C:/Users/eyupa/Documents/Cerebras 2/fsai_cho_feasibility_20260929_v1/`.

| Evidence | SHA256 |
| --- | --- |
| `FREEZE.json` | `0baa24a2ea8dbc7716a62c53fe2aa1a11732c683188598ff7c161a595eb8f9ce` |
| `evidence-v1/candidates-terminal.json` | `c73e678ec8d35596006a5db6516c796cf69ed0d441590a148a16adbdacdfa65f` |
| `reference-v1/result.json` | `a010b7d5402adcd619f2391960c29d8c9e30ff0a2b11c6c9b5c46bccae8cebc9` |
| `audit-v1/audit.json` | `509c63522cbf6a9ecb8cda33941ceff1407033c6ea179a9bd502956e1467bc28` |
| `summary-v1/COST_LEDGER.json` | `655604f934a234dee706574a502085b1260a88a868fa0b5ad75d66f2f2e56df4` |

The four `*-capture-v1/result.json` receipts for campaign, reference, audit and summary report return code 0, known termination, no timeout and no failure. This review checked their stdout/stderr hashes and reviewed-script bindings. Their chronological windows are 19:58:41–19:58:52, 19:59:27–19:59:28, 19:59:49–19:59:52 and 20:00:11–20:00:12 UTC respectively. Reference creation followed candidate termination; the audit binds this order and the exact candidate/reference intent, process and log receipts. This is reviewed source/process/package isolation, not an OS-level reference-access trace.

Independent release reconciliation found:

- 288 records and 288 distinct `(repeat, arm, step)` keys; no missing cases, online failures or terminal fatal error.
- 768 record/trace/factor hash checks matched (factor files referenced more than once are counted more than once; this is not a count of unique files).
- All 54 ledger scope rows were independently re-summed from saved per-frame JSON: all16, bootstrap4 and evaluation12 for six arms and three repeats. Method seconds, H, updates, checkpoints, factor products and scalar reductions agreed.
- All 18 all16 aggregates agreed with the independent audit. Each record's disjoint component sum exactly matched its method time in this release calculation. Nested timing components were not re-added.
- Campaign wall time 10.232320300012361 s = method 6.950086900324095 s + evidence writing 2.439351900247857 s + orchestration residual 0.8428814994404092 s. Reference/audit/summary processes are separate from this campaign wall time.

These checks reconcile saved records; they do not independently remeasure elapsed timing.

## Numerical acceptance and audit coverage

The independent audit reports `PASS_INDEPENDENT_SAVED_ACTION_ENDPOINT_AUDIT`, complete 288-record coverage and all 288 endpoints accepted and sequence-eligible. Worst reported original-order represented-H32 endpoint values are:

| Metric | Maximum across 288 | Frozen gate |
| --- | ---: | ---: |
| Fixed-gate residual eta | 4.777388704743313e-7 | <=1e-6 |
| Maximum charge error | 6.598461401302602e-7 | <=1e-6 |
| Scaled neutrality | 2.722592548252268e-8 | <=2^-24 |

Residual and charge-error maxima occur for Jacobi-cold frame2; the neutrality maximum occurs for Jacobi-cubic frame8. Equivalent repeated traces can share extrema, so a displayed repeat identifier is not a unique extremum claim.

There were exactly 16 planned/actual represented-H32 FP64 KKT reference solves, after terminal custody. Their independently checked maximum residual is 1.6031798652192126e-15, neutrality 3.727762437719449e-16 and KKT infinity residual 1.0658141036401503e-14, below the separate reference gates. Source H64 or source LAMMPS charges were not used as acceptance substitutes.

The saved-action audit independently replayed 590 factor products and 1,351 constrained actions in repeat0; repeats1/2 were checked for arraywise identity to repeat0 and independently recomputed endpoints. All 288 endpoints were recomputed. History provenance, checkpoint/first-pass behavior, restart/count bookkeeping, transpose/coefficient custody and construction certificates were checked within the documented audit. This is **not** complete independent factor construction, full PCG recurrence replay, bitwise replay of all H products, a global SPD proof, or native numerical qualification.

## Work counts: useful mechanism evidence, not cycle evidence

All three repeats gave the same counts below for the whole 16-frame, setup-included scope.

| Arm | H products | Updates | Checkpoints | Restarts | Factor products | FP32 scalar reductions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Jacobi-cold | 905 | 818 | 87 | 55 | 0 | 8,853 |
| Jacobi-cubic | 351 | 302 | 49 | 17 | 0 | 3,427 |
| Fixed-cold | 123 | 90 | 33 | 1 | 212 | 1,195 |
| Fixed-cubic | 69 | 36 | 33 | 1 | 104 | 655 |
| Fresh-cold | 112 | 80 | 32 | 0 | 192 | 1,088 |
| Fresh-cubic | 58 | 25 | 33 | 1 | 82 | 545 |

Fixed-cubic versus the stronger Jacobi-cubic start reduces recorded H products by **80.3419%** and scalar reductions by **80.8871%**, while adding 104 factor products and paid setup/construction. H products are different operations from factor products and cannot be added with equal cost. Nor can this ratio be converted into native cycles or wall time.

Bootstrap/evaluation counts reinforce the chronological accounting: fixed-cubic has 20+49 H versus Jacobi-cubic 141+210 H. The primary cost conclusion must still include bootstrap and setup, not select evaluation12 to obtain a preferred speed claim. Fresh-cubic uses 11 fewer H than fixed-cubic but rebuilds its factor every frame; this is evidence of a work/setup tradeoff, not evidence that fresh is the practical winner.

## Timing result and crossover interpretation

The strongest relevant accepted Jacobi control here is Jacobi-cubic. Whole16 disjoint method seconds are:

| Repeat | Fixed-cubic seconds | Jacobi-cubic seconds | Paired saving |
| --- | ---: | ---: | ---: |
| 0 | 0.08628960011992604 | 0.08204730012221262 | -5.170554% |
| 1 | 0.08789850005996414 | 0.2468359001504723 | +64.389904% |
| 2 | 0.320036099961726 | 0.3014751000737306 | -6.156727% |

The ratio of medians gives +64.389904% saving, but the **median paired saving is -5.170554%**: the candidate is slower in two of three matched repeats. Neither number should be substituted for the other. In particular, “64% faster” would conceal the failed robust gate. All eight preregistered FSAI-versus-Jacobi comparisons fail the combined stable-host-benefit gate; all four practical gates against both Jacobi starts are false.

Fixed-cubic is faster than Jacobi-cold in all paired repeats, but the distributions overlap and the stronger Jacobi-cubic comparisons fail. Choosing only the cold control would not establish the requested practical superiority.

For fixed-cubic versus Jacobi-cubic, no cumulative faster prefix or sustained-to-frame15 crossover appears in repeats0 or2; repeat1 is faster from frame0. Therefore there is no repeat-stable measured amortization point within this observed trajectory. Fixed-cubic versus Jacobi-cold crosses at frames3,0,6 for repeats0,1,2 respectively. Those observed zero-based prefixes may be reported with their baseline, but cannot be converted into an invariant break-even frame, extrapolated beyond frame15 or transferred to native residency.

Time instability is visible in input loading and setup as well as solving. For example Jacobi-cubic input-load totals are approximately 0.02984, 0.08521 and 0.08467 s. This supports caution about the instrumented short host campaign; it does not identify a particular scheduler, thermal or contention cause. No confidence interval or independent population replication is established by three repeats of one exposed trajectory.

## Legitimate scope and next decision

The released result is a successful **CHO105 host arithmetic transfer/development screen** for the unchanged factor rule and original identity-order instance. All16 frames were previously exposed. Neither frame7 nor15 is a holdout, and the changed ordering instance relative to Water prevents a pure-chemistry causal comparison. Dataset redistribution remains local-only-pending-review; private research custody is not a new public license.

The native dossier identifies actual controller insertion points and a possible serialized message-passing extension, but its source-only record does not prove factor gather/GT transport, callback ownership, live-buffer aliases, new linked fit, arithmetic behavior or cycles. The host's initial paid Hq and its SUM/H arithmetic also differ from the selected native parent. Host counts are not the native trajectory or a new runtime bound.

The best-supported next question is narrow: **can one fixed CHO factor action and its transpose be implemented with exact saved-coefficient/w readback and a nonconflicting bounded message schedule, while fitting a freshly compiled matched control/candidate pair?** A conditional proposal to answer that question is scientifically motivated by the accepted deterministic work reduction. It is not motivated by a passed timing gate, which did not occur.

Before promotion, the proposal must specify matched policy1 H arithmetic and diagnostics, factor arithmetic/order and failure caps, new transport/task ownership, byte/lifetime accounting, actual compiler-fit evidence, independent readbacks, fresh complete operation bounds and explicit user authorization. Subsequent runtime/reuse claims would additionally need a matched accepted-solution comparison and actual chronological native sequence evidence. The current campaign must remain frozen; new tuning, changed tolerance, best-repeat selection or a post-hoc rerun cannot repair this experiment's host-gate FAIL.

No material release-accounting error was found in the checked evidence. Publication-quality claims still require an appropriate native or clearly host-scoped contribution, strong fair comparisons, broader independent validation and preserved replay limitations. This review neither promises publication nor treats failure of one timing gate as evidence that nothing useful was learned.
