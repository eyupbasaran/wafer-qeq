# Validation-cost options for the resident 1D solver

This is a source-only assessment. No source changes, preparation, compiler, simulator or scientific runs were performed for this note. A decision should follow the measured one-H result; the loop counts below do not predict cycles or speedup.

## Source and scope

The reviewed source is `selective_exact_full_source_v1/review-v1/kernel.csl`. It is a local full-solver preview with 1,000 owners, three rows per owner and N=3,000. Line references below refer to that file. The frozen SUM-gather full source at `full_source_v1/candidate-v1/source/kernel.csl` repeats the corresponding validation in the same lifecycle positions.

## 1. Validate immutable CSR once per cold solve

`validate_input_matrix()` checks row-pointer bounds, column bounds/order and coefficient finite-normal-or-zero policy at lines 102–114. `start_operator()` calls it at line 562 before every H product. The CSR arrays have initialization assignments at lines 19–21 and no later assignments in this source. They nevertheless have writable host exports at lines 995–1012.

The immutable checks can move to cold startup if the execution contract continues to authenticate all compiled CSR initializers, permits no matrix H2D writes or alias writes, and admits exactly one cold solve with no matrix updates. Keep the run/epoch/mode checks and three current owner-input checks at lines 97–100 on every H call.

A startup validation failure must enter `pilot_error()` before the existing phase 100 startup collective (lines 958–981). The collective propagates any owner's error before continuing (lines 800–803). Do not store startup failure only in `status[2]`: `start_operator()` clears that array at line 551. A hoisted implementation must preserve fail-closed behavior and reject invalid CSR before row arithmetic.

## 2. Consider the replicated-vector scan only under an exact-copy invariant

`finish_gather()` scans all 3,000 replicated values on every owner at line 170. The vector changes each H, so this scan cannot simply move to startup. It is redundant only under a separately qualified contract: all current owner inputs pass the per-H finite-normal-or-zero check; PRECHECK/READY globally reject any owner error; the exact-copy exchange delivers every current owner word to its proper slot; and asynchronous streams retire before row arithmetic.

The source uses bit-preserving `@mov32` transfers (lines 230–279), explicit send/receive retirement (282–300), 39 row stages followed by 24 column stages, and monotone epoch checks (302–384). Owner inputs canonicalize signed zeros before the exchange (509–512). Retain the three owned-word echoes (171–174), stage/epoch guards, PRECHECK/READY/DONE error propagation and arithmetic-result checks.

Removing the full scan narrows runtime fault detection. Existing sampled native readback does not establish complete replication on all 1,000 owners. The current regularity scan also cannot detect stale-but-finite or wrongly routed finite values. Therefore the proposed replacement depends on the authenticated transport invariant; it is not a claim that all native replicas have already been verified.

## Source-loop counts

The frozen matrix has 1,259,670 active coefficients. Across all 1,000 owners, for K H products:

| Potential change | Removed validation-loop iterations |
|---|---:|
| Validate active CSR entries once | (K−1) × 1,259,670 |
| Validate the three row boundaries once | (K−1) × 3,000 |
| Eliminate the full replicated-vector regularity scan | K × 3,000,000 |

For the retained host-model example K=57, these counts are 70,541,520 active-entry iterations, 168,000 row-boundary iterations and 171,000,000 replicated-value iterations. If the full vector scan is retained for the first H and omitted later, the last count becomes 168,000,000. These counts are neither native instruction counts nor a prediction that the native solver takes 57 H products.

Keep the 3,000-word zero-fill at line 508 unchanged in this assessment. Removing it would be a separate change requiring its own transport and stale-state argument.

## Timing boundaries and matched comparisons

CSR validation runs before PRECHECK and therefore before the per-H READY timestamp at line 485. Hoisting it may reduce full-solver work, but cannot be credited as reducing the currently measured READY-to-DONE H interval. The full replicated-vector scan at line 170 is inside that interval.

Cold-start timing must include the one-time CSR validation, or report it separately as paid setup. Inserting it before the existing `pilot_clock_at(0)` at line 980 would hide that cost. Preserve a comparable start boundary when changing placement.

Use matched validation policies for comparison arms. Do not attribute a difference between trimmed exact-gather code and heavily validated SUM-gather code entirely to communication. Any scan removal for the SUM implementation requires its own one-owner-per-lane and reduction-arithmetic invariant; the exact-copy argument alone does not qualify it.

All compiled-source/initializer identity checks, per-H lifecycle and error collectives, finite arithmetic-result checks, output/protocol checks and independent final residual, charge-error and scaled-neutrality gates must remain. The next decision should use the measured one-H breakdown, without speculative cycle extrapolation.
