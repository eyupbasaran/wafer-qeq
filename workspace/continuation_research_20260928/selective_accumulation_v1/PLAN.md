# Selective accumulation for a complete cold CHO105 solve

Prospective source-only feasibility review, 28 September 2026. This file does
not authorize or contain a candidate, host solve, compilation or runtime.
Root owns any later admission and remote operation.

## Decision

This is a feasible bounded implementation experiment on CHO105. It has a clear
possible benefit: ordinary FP32 accumulation can remove compensation work from
the many search-direction products, while compensated products remain available
for every true-residual checkpoint. A complete accepted solve may become faster.
There is no measured selective-policy gain yet. Extra iterations, checkpoints,
code size and branch overhead could erase the arithmetic saving.

Proceed only as an altered accumulation policy with the existing numerical
requirements unchanged. Do not describe it as a new solver algorithm, a proof of
convergence, a 3000-atom result, or a publication-quality contribution by itself.
Selective accuracy and reliable-update ideas have prior art; novelty remains an
independent research question.

## Frozen comparison anchor

The accepted local numerical readout is
`../cho105_review_v1/actual-terminal-v1.json`. Root supplies its completed outer
source/ELF/process/receipt/ACK custody join. Its observed quantities are:

| Quantity | All-compensated control |
|---|---:|
| Complete system | Original-order CHO105, frame zero, 105 atoms |
| PE geometry | 5 by 7; three vector entries per PE |
| Updates / checkpoints / H products | 48 / 3 / 51 |
| Logical Hp / logical Hq | 48 / 3 |
| Restarts | 2 |
| Solver SUM collectives | 560 |
| Complete cold root bracket | 3,708,288 cycles |
| Last Hq READY-to-DONE bracket | 50,138 cycles |

The last-Hq bracket is one observation. Multiplying it by51 does not establish
the full SpMV fraction, and it is not an average Hp timing. Root cycles, not VM
wall time or the last-H bracket alone, are the primary complete-solve comparison.
The 48 eligible Hp calls are94.1% of H calls, not94.1% of execution time.

Source anchors:

- Complete control: `../cho105_resident_v1/candidate-v1`, manifest SHA-256
  `d095a8dd1df476c61d4da4fa2caca6befa1e618f02f287020b8d4bd803bb455e`.
- Its native module SHA-256:
  `9a08f5252f9cf450e89219a54f12a4e511c09f873e3cd633fb422741161d1bfa`.
- Original ordinary SDK-derived module:
  `../../continuation_research_20260926/sdk_bridge_source_v1/candidate-v2/source/hypersparse_spmv/pe.csl`,
  SHA-256 `cbf2b533632adb12297bc4a4d8605739a7d58a0d01ab3df458971df4d93e717b`.
- The exact ordinary-to-compensated arithmetic diff is preserved in
  `../../continuation_research_20260926/sdk_compensated_bridge_v1/candidate-v1/changes.diff`;
  its derivation is in the sibling `derive.py`.

The earlier ordinary two-call numerical screen used checkpoint q55/q48 inputs.
Its primary product-error acceptance does not certify the firstp of a new cold
solve. Its Hq proxy error-budget screen was indeterminate. Both observations
motivate keeping accurate true checks; neither forecasts this trajectory.

## Two policy axes must remain distinct

The present native variable `h_mode` selects a transport/protocol path:

| Existing physical h_mode | Meaning |
|---|---|
| 0 | Parallel SDK-derived train/reduction path; currently compensated |
| 1 | Gather, Q_READY and ordered Kahan carry path |

The proposed policy must keep physical h_mode0 for **both** logical purposes.
Passing logical Hq mode1 through to `start_h` would activate a different protocol
and invalidate the intended comparison. In particular, it would reopen the
ordered-carry path currently being pruned in the separate3000-row fit experiment.

Add a separate internally latched arithmetic selector, derived from the existing
logical purpose `pilot_status[22]` before any native task starts:

| Solver purpose | All-compensated policy | Selective policy |
|---|---|---|
| Logical Hp, purpose0 | Parallel Neumaier | Ordinary SDK-style FP32 |
| True checkpoint Hq, purpose1 | Parallel Neumaier | Parallel Neumaier |

The selector is fixed for an entire H epoch and changes only after completion of
the previous epoch. `run_config[1]` and `epoch_config[1]` remain physical0.
No host-dependent arithmetic selection, residual-dependent precision tuning,
new checkpoint input, intermediate launch or numerical host steering is allowed.

## Smallest defensible source change

Use the accepted CHO105 source as the parent. Do not mix in unrelated dead-code,
partitioning, queue, DSR, timing or reset optimizations. A future candidate needs
a new ABI/policy identity because arithmetic status semantics change.

1. In the resident bridge, pass the internal logical purpose to an explicitly
   separate accumulation-selector argument or setter. The native entry validates
   the selector and latches it before calling `spmv`. Keep its physical mode0.
2. In `compute_north_fn` and `compute_south_fn`, retain the existing compensated
   branch, including its explicit FP32 product and Neumaier operations. The
   ordinary branch restores the corresponding original SDK-style update.
3. In `start_reduce`, retain the accurate four-partial merge of
   `(sN,cN,sS,cS)`. The ordinary branch uses the original `sN+sS` merge. Zeroing
   corrections while still doing four compensated merges is not an ordinary
   implementation and would leave most of that overhead in place.
4. Switch owner accumulation consistently in all three locations: locally
   owned partials in `start_reduce`, remote arrivals in `reduce_local_west`, and
   remote arrivals in `reduce_local_east`.
5. In `post_processing`, add owner correction only for the accurate policy.
   Preserve the common once-only completion guard and output/lifecycle checks.
   The ordinary branch must not add an otherwise unnecessary +0, which can
   change signed-zero behavior and does not match the original ordinary path.
6. Keep correction storage and unconditional correction clearing in
   `zero_out_flags_and_data` for **both** policies on this first experiment.
   This controls the reset boundary and prevents stale Hp/Hq state. Skipping
   clears is a separate optimization and is outside this test.

Do not implement the whole policy by adding a branch only inside
`compensated_add`: north/south merging and final correction also differ, and
four-partial merge calls would otherwise remain. Conversely, duplicating the
entire native module is unnecessary and risks much larger task/code storage.

The original ordinary source uses a multiply/update expression where the compiler
may choose fused or unfused instructions. Call the candidate SDK-style ordinary
FP32, not bitwise-equivalent to a serial CPU sum or to an older binary. The same
first-Hp empirical gamma117 gate still applies to actual returned output.

## Policy observability and comparison fairness

A small separate arithmetic-status export is preferable to silently repurposing
ABI29 fields whose zero values are already audited. A possible eight-word design
records policy ID, latched epoch, logical purpose, arithmetic selector, ordinary
entry count, accurate entry count, first-Hp selector and error count. Final values
must agree on all35 PEs. Source review must also establish that ordinary mode is
unreachable on every logical Hq call. No added fabric message is required.

For selective policy, ordinary entries must equal completed Hp count K, accurate
entries must equal completed Hq count C, and their sum must equal H=K+C. For the
all-compensated policy, ordinary entries are zero and accurate entries equal H.
The first-Hp selector is ordinary only in the selective arm. The final selector
is accurate in both arms. Any inconsistent epoch/purpose/selector increments an
error and prevents acceptance. Capture initial zero state and final full status.

The first comparison against the preserved accepted ABI29 run is an
implementation-to-implementation observation under identical problem, method,
quality and root-bracket definitions. For a stronger matched-policy attribution,
prepare an all-compensated control from the same selector/census scaffold and
freeze both policies before their outcomes are viewed. It must use the same
matrices, cold inputs, source layout, diagnostics and boundaries. A compile-time
policy setting avoids adding a host numerical input. The selector/census overhead
and resulting layout effects remain included in the measured implementation.

No successful old run is overwritten or silently relabeled as the new common-
scaffold control. If the additional matched control does not fit the remaining
window, report the weaker comparison honestly and defer causal attribution.

## Expected overhead and code/memory risk

- CHO105 already retains two15-float correction buffers plus three owner
  corrections:132 bytes per PE. Selective execution does not remove that storage,
  because checkpoint Hq still needs it.
- A proposed eight-u32 census plus one selector is about36 declared bytes per PE,
  before compiler padding, spills, locals, task data and code. This is an estimate
  of new declared data only, not a compiled-footprint guarantee.
- The accepted compile's maximum low image end is42,032 bytes; the gate is48,128,
  leaving6,096 bytes of observed low-image headroom. Dynamic branches and extra
  ordinary bodies can consume code/storage despite the small new data array.
  Require a new actual linked-image and all35 initialized-matrix audit.
- Branches inside the two nonzero loops add roughly one selector decision per
  nonzero unless the compiler hoists or specializes them. Ordinary products avoid
  compensated-add difference, correction and magnitude-selection work; actual
  instruction savings must not be guessed from CSL source counts.
- Merge and owner-accumulation branches, epoch latching and census updates add
  smaller per-row/per-H costs. Accurate Hq may be slightly slower than the old
  pure-compensated binary because it now also pays selection overhead.
- Matrix traffic, transpose conversions, setup, allreduce transport and normal
  solver arithmetic remain. There is no direct reduction in communicated words.
- Changed Hp rounding can increase or decrease K, C, restarts and solver SUMs.
  A faster single product can still produce a slower accepted complete solve.

A useful prospective accounting model is
`T = setup + sum(Hp costs) + sum(Hq costs) + scalar/collective work + policy cost`.
The source identities imply `H=K+C` and `SUM=11K+9C+5`; they do not imply constant
per-H or per-SUM costs. Compare measured complete root cycles and actual counts.
For this fixed baseline, any accepted improvement requires fewer than3,708,288
cycles. A predeclared practical follow-up threshold of at least10% would mean
at most3,337,459 cycles; this is a research-priority threshold, not a relaxed
correctness requirement or a promised result. A tiny one-run gain is weak evidence.

## Prospective checks before any launch

1. Independently enumerate source changes. Keep all35 matrix modules, CSC arrays,
   original H32/chi32/B, ownership, transport resources and solver recurrence
   unchanged. Verify the accurate arithmetic bodies retain their operation order.
2. Explicitly reject physical mode1, purpose/selector mismatches, selector changes
   while active, repeated entries, stale epochs and source branches that can send
   logical Hq into ordinary accumulation.
3. Host-only small arithmetic and state-machine tests must exercise north/south
   accumulation, the four-partial versus ordinary merge, each owner-arrival path,
   and final correction. Include cancellation-heavy values and signed zeros.
   These tests qualify logic, not native compiler arithmetic or the full trajectory.
4. Test transitions accurate-to-ordinary, ordinary-to-accurate and repeated calls
   of both types with deliberately poisoned corrections. Unconditional reset
   must remove prior-epoch state before either path starts. Ensure unexpected
   Q_READY retains the fail-closed behavior and cannot initiate ordered carry.
5. Freeze the policy manifest, new ABI/export contract, actual input pins,
   numerical auditor and negative tests prospectively. Add only policy-census
   gates to the existing mathematical acceptance rules; do not tune thresholds
   or checkpoint frequency after looking at candidate output.
6. After a separately authorized fresh compile, verify every actual initialized
   compute ELF and retained auxiliary image, full file inventories, image fit,
   entry/export addresses and compile receipt/ACK. Source-level similarity alone
   is insufficient. Any optional first-product native probe would need its own
   prospective scope and cannot be passed off as a completed solve.

No host cold-solve predictor is needed to authorize this small engineering test.
A serial CSR host recurrence is not a faithful proxy for the asynchronous SDK
ordinary association. If a host screen is later considered, label it as a separate
robustness screen and do not use it to supply q or tune against reference output.

## Complete-solve acceptance remains unchanged

The native operation, if later admitted, is one cold autonomous solve with only
immutable chi/B input, no supplied checkpoint, no host numerical steering, the
same200-update/400-H caps, period16 checkpoints, P2 projections, restart rule,
setup charge, transposition and whole-root timing boundaries. Changing arithmetic
can change which unchanged condition triggers; checkpoint counts need not match.

After terminal retrieval, require the existing all-owner lifecycle, clocks,
complete initial/final matrix persistence, raw-wire joins and custody gates, plus
the new policy census. Then require all of the following:

- Native reason1, online residual at most5e-7, scaled neutrality at most2^-24.
- Original-order represented-H32 independent endpoint projected relative residual
  at most1e-6; maximum charge error at most1e-6; scaled neutrality at most2^-24.
- Exact empirical gamma117 inequalities for all105 first-Hp entries using the
  saved actual firstp and for all105 last-Hq entries using final `row_input_bits`,
  bit-bound to canonical terminal post-P2 q. The pre-P2 snapshot is not that operand.
- The same conditional final-gradient/reported-scalar checks, without a new claim
  of full-recurrence replay, universal Neumaier bounds or compiler-division proof.

Reject a claimed gain if either product gate or any endpoint/custody gate fails.
A cap, numerical error, source/ABI mismatch, timeout or retrieval uncertainty
remains visible. Preserve it and do not retry or weaken the contract to get a gain.
Individual intermediate H products remain unobserved in this capture; counters
and authenticated source establish the policy, not independent per-product truth.

## Interpretation and stop criteria

- Accepted and materially faster: a genuine small-system implementation result
  worth following with larger systems, more frames, matched repeats and controls.
- Accepted but similar/slower: stop this variant; inspect K/C and census to learn
  whether arithmetic savings were lost to overhead or trajectory changes.
- Cheaper kernels but slower complete solve: report the complete-solve regression.
- Numerical failure: the policy is inadmissible under the current requirements;
  keep compensation or investigate separately without relaxing the tested gate.

Even a large CHO105 gain is not automatically a strong paper. It would establish
a useful mechanism and a real complete-solve result on one small system. Broad
scaling, accuracy stability, a credible comparator and a distinct contribution
beyond known selective-accuracy/reliable-update ideas would still be required.
