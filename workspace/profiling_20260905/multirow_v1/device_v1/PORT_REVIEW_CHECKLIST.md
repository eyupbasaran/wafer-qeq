# Multirow device-port review checklist

2026-09-05. Independent source review only. This file does not authorize or record a compiler, simulator, VM, or science execution. The initial checklist was prepared before the new kernel draft existed. Draft-specific findings belong in the final section.

Reviewed basis: frozen M3 full-solve allbuffers PE/layout, its vendored `third_party/cerebras_allreduce/{pe,layout}.csl`, frozen `m1_reference.py`, and `profiling_20260905/MULTIROW_DESIGN_REVIEW.md`. The host-only packing module is separate from device qualification.

## Scalar arithmetic order to match

The vendored reduction does not seed zero and sum left to right. For each scalar lane, let `c[y,x]` be the already-folded local PE contribution. The rightmost PE retains its own contribution as the accumulator and receives columns 0 through W-2 in order. The bottom-right PE then retains the bottom-row partial and receives row partials 0 through H-2 in order:

```text
row[y] = c[y,W-1]
for x = 0 .. W-2: row[y] = f32(row[y] + c[y,x])
total = row[H-1]
for y = 0 .. H-2: total = f32(total + row[y])
```

Evidence: vendored `pe.csl:437` sets width-1/height-1 receives; `:616` accumulates into the last PE's existing buffer; `:819` and `:870` configure ordered switches. Frozen `m1_reference.py:131-148` explicitly models the same order.

For R=1, pass the one row's contribution through without adding an extra initial +0.0. For R=3, define local terms in local-row order and use `c=f32(f32(term[0]+term[1])+term[2])`, with each product itself rounded as in the original scalar expression. This avoids an extra arithmetic step in R=1 and makes the R=3 oracle unambiguous. A zero-seeded local fold can canonicalize -0.0 even before the mesh reduction. Changing R and mesh dimensions still changes parenthesization and may change PCG stopping decisions.

- [ ] Kernel and host oracle agree on local fold seed, local-row order, product rounding, then the last-PE mesh order above.
- [ ] No generic `numpy.sum`, pairwise sum or FP64 sum is called a bitwise oracle for those FP32 scalar reductions.
- [ ] R=1 requires scientific/trace parity with its established reference; R=3 requires the same stopping rules and accuracy gates, with actual stopping/refresh differences disclosed.

## Source defects to actively search for

- [ ] Separate `pe_rank=py*W+px` from `global_row=R*pe_rank+l`. Every gather lane, diagonal lookup and ownership output uses the intended identity.
- [ ] All row arrays have R or 2R entries; ELL arrays have R*66 entries. ELL slot index is `l*66+slot`, vector-state index is `2*l+rhs`.
- [ ] Preserve the 4,148 union ELL slots in their original row order, including 14 zero-valued frame-zero slots. Do not regroup local/remote terms yet.
- [ ] `fused_spmv` starts each row from its own diagonal term and visits that row's slots for both RHSs. Reset both accumulators per row.
- [ ] Gather remains 210 lanes for R=1 and R=3. Zero-fill once, insert all 2R owned values, then call the collective once. Global inactive RHSs insert +0.0 in every owned lane.
- [ ] `gather_x` remains the ADD path; retained source predictor negative zeros must be interpreted under the existing ADD-gather semantics.
- [ ] Every row is updated/cleared in `start_solve`, failure exits, `process_php_scalars`, `process_rho_scalars`, refresh handling, inactive-direction handling and charge reconstruction. A remaining `q_local[0]=0`, `p_local[0/1]=0`, `inverse_diagonal` scalar or `diag[0]` outside an explicitly R=1 helper is suspect.
- [ ] No copied exact-route entrypoint remains callable: its pair/width-word transfer formulas assume one atom per PE.
- [ ] Compile guards bind N=105, degree=66, records=128, refresh=8 and only supported `(R,W,H)` configurations; the number of PEs is `W*H`, not N.
- [ ] Charge denominator gamma uses 105 atoms. Do not replace it with the PE count.

## Every local scalar family must fold all rows

| Original function/family | Numerical lanes that need the local fold | Flag requirements |
|---|---|---|
| `prepare_initial_scalars` | RHS squared norms, residual squared norms, r*z, both RHSs | OR per-RHS failures across rows and validate all local accumulated sums |
| `prepare_php_scalars` | p*Ap for both RHSs | OR nonfinite Ap/product and local-sum overflow |
| `process_php_scalars` | Recursive residual squared norms after all row updates | OR nonfinite x/r/product and local-sum overflow |
| `prepare_refresh_scalars` | Fresh residual squared norms | OR row failures and local-sum overflow |
| `start_rho_reduction` | r*z after each row's Jacobi operation | OR z/product failures and local-sum overflow |
| `process_rho_scalars` | No new numerical reduction; update each row's direction | OR direction failures across rows before flag reduction |
| `prepare_final_scalars` | Fresh norms, sum(s), sum(t), sum(abs(t)) | OR row failures and local-sum overflow |
| `process_final_scalars` | Sum of every row's reconstructed q | OR q failures and local-sum overflow |

- [ ] A loop uses accumulation, not repeated `collective[k]=term` that leaves only the final row.
- [ ] Global scalar metadata (`alpha`, `beta`, `rho`, thresholds, stats) remains one shared set per RHS, not one independent solver per atom/PE.
- [ ] A bad row sets a local flag; it must not independently branch around a collective or finish the PE before global agreement.
- [ ] Invalid terms are neutralized as required by the original safety policy, then a global flag makes the RHS fail. A later valid row cannot reset a flag already raised by an earlier row.
- [ ] A local accumulation that overflows must set a flag even if every individual term was finite. If clearing the whole affected local sum on failure, kernel and diagnostic oracle agree about that failure behavior.
- [ ] `active_s/t`, convergence candidates, reliable refresh decisions and the iteration counter remain globally consistent after each completed collective. Do not set active flags inside a local-row loop from a row residual.

## Trace, status and probe contract

- [ ] `p_trace`/`ap_trace` hold `2*R*128` FP32 values each. Event/local-row/RHS offset is `(k*R+l)*2+rhs`; each event increments the counter exactly once per PE, after all R rows have their trace entries.
- [ ] Masks remain `[PE,128]`; timestamps remain `[PE,128,6]`. There are 35 physical records at R=3. Canonical atom traces reconstruct `[105,128,2]` by the ownership map.
- [ ] Capacity is checked before any trace write; unused slots remain zero and completed-count/path-count metadata agree.
- [ ] Status has an explicit versioned meaning for PE rank versus row IDs/row lengths. The host must not reuse old `(105,...)` status reshapes for per-PE outputs.
- [ ] The input/ownership probe exposes all row IDs and exact uploaded diag/length/column/value/RHS/predictor bytes, or a documented deterministic comparison of the same fields. Distinct values across rows and RHSs are required to catch a replicated-first-row error.
- [ ] A gather probe uses distinguishable atom/RHS values; verifies every global vector lane on every PE; and verifies inactive +0.0 separately. A unique-owner ADD gather is not an arbitrary-bit allgather: do not demand sign preservation for -0.0 or permit NaNs and infer valid science from them.
- [ ] If a scalar probe exists, include cases that distinguish reduction order, rather than only small exact integer sums. Example: rightmost row accumulator `2^24`, column 0 `-2^24`, column 1 `1`, all other contributions zero; the documented row reduction returns 1 while a common left-to-right fold returns 0. A corresponding bottom-row/row0/row1 placement distinguishes column order. Keep these diagnostic inputs isolated from CHO105 science inputs.
- [ ] The one-update probe preserves the existing diagnostic-only termination statuses, Q-not-attempted meaning and one recorded p/Ap event. It must not pretend to be a converged full solve.
- [ ] The probe runner validates completion and expected counts before interpreting scientific arrays/times, and records exact source/shape/parameter provenance. A passing host packing test is not a passing device probe.

## Resources and timing boundary

- [ ] Keep the vendored allreduce resource ownership: routable color 8, input/output queue 2, explicit destination/src0/src1 DSR 1, task IDs 17-20. The layout passes all four task IDs even though one source comment says three entrypoints.
- [ ] Preserve memcpy's existing queue 0/1 and task 21-23 reservations. Removed exact exchange resources (queues 3-6, DSR 2/3, tasks 14-16, its output microthread) are free only if every corresponding import/configuration/use is also removed.
- [ ] Synchronous vector zero-fill must finish before owner insertion and before allreduce; do not overlap use of a collective buffer or its descriptors with an active collective.
- [ ] Allreduce data and control wavelets retain the same queue/microthread ordering. Its source explicitly warns that separate ordering can switch routes before all data is sent. No local asynchronous operation may reuse an active DSR or queue accidentally.
- [ ] Check all row, trace and buffer indices/extents against CSL i16/u16 limits. The initial R=3 trace length is 768 FP32 elements, and ELL length is 198; these fit the intended index range but do not establish memory fit.
- [ ] At R=3, the two row traces alone use 6,144 bytes, gather times 1,536 bytes, active masks 512 bytes, ELL arrays 1,584 bytes, global-vector staging 840 bytes, and each 2R state vector 24 bytes. Probe snapshots and retained dummy/exchange arrays add to that. Check actual compiled code/data/stack/SDK footprint per PE; no fit claim from array totals alone.
- [ ] The whole-solve start/end boundary remains aligned with the qualified reference. Do not move trace resets or validation into/out of the timed interval without documenting the difference.
- [ ] Reference-clock correction uses W/H and actual PE coordinates, with 35 samples for R=3. Old fixed 15-by-7 helpers are not imported unchanged.
- [ ] R=1 new-source timing may change from code layout/compiler effects; it needs measurement. R=3 versus R=1 includes changed granularity and collective topology. Only the later same-35-PE gather/halo pair can isolate a communication-path change.

## Draft-specific review

**Probe source-review gate: passed.** No source-specific blocker was found for the declared R=1 and R=3 transfer/gather/SpMV/dot probe campaign. This is a local source-review result, not a compiler result, a device-probe result, a full-solve qualification, or permission to execute remotely. No VM, compiler or simulator was invoked for this review.

Reviewed draft identities (SHA-256):

| File | SHA-256 |
|---|---|
| `pe_multirow_control.csl` | `f0d11f33759857b43f7ff41e41541f3a245d365a74f7c58ec5e186c08ae325ea` |
| `layout_multirow_control.csl` | `6d95092fec3e7de1ebfe7854138cc4e6c13fb815ed80dd950d4285c176800cab` |
| `run_probe.py` | `62203c86cff339cd88a4aa3b590839ab57afc0dcc369028e9a6b35054d78ad7d` |
| `run_campaign.py` | `e31762da313fde04f5bfc3181a7b955df9b55f044b406f7ceebebe9f8c0736aa` |
| `reference.py` | `90e73ef943d58913d31264661f6aba34fee23508256b3a5c51980b1f7399be9b` |

Concrete checks:

- The layout admits only the two stated `(R,W,H)` configurations and preserves color 8, four reduction tasks 17--20 and memcpy reservations. The PE reduction import uses queue 2 and DSR 1. No exact-route module, exact entrypoint or former queue/DSR configuration remains.
- Row-state declarations, `init_row_ids`, `fused_spmv` and `prepare_gather` agree with `global_row=R*rank+l`, interleaved local RHSs and the 210-word RHS-major collective. Each ELL row retains its own diagonal, length and ordered slots. No unexplained single-row `diag[0]`, `q_local[0]` or `p_local[0]` update remains.
- Every numerical scalar family listed above uses `accumulate_local`: row zero seeds the lane, later rows add in FP32, and a local overflow sets a persistent failure flag. RHS-active state changes follow shared reduced quantities. Local invalid rows do not skip a collective.
- Solver trace offsets are `(event*R+l)*2+rhs`; each event advances once per PE. Masks and timestamps remain PE records. The original trace/reset-versus-start-timestamp boundary is retained. These are static checks; the current probe does not execute these solver branches or qualify their timing.
- The probe path is `probe_spmv -> 210-word gather -> ordered local SpMV -> 2-word dot reduction -> finish_probe`. Invalid local ELL metadata is checked before local indexed SpMV loads; an invalid-input marker propagates through the final collective. The probe has no call to `start_solve`, `enable_timer`, `sync` or `reference_timestamps`. The vendored collective still has its own timestamp bookkeeping, which is not read or presented as performance evidence.
- `run_probe.py:66-126` parameterizes transfer extents by physical PE count and R. It uploads six frozen fields plus the distinct probe vector, reads all seven back, and requires byte equality before its sole `launch('probe_spmv')`. In particular, the initial predictor is echoed before any ADD operation can change a negative zero. The same row-to-local and column-major-wire transformations are inverted on D2H. Global outputs remain `[PE,210]`, dot outputs `[PE,2]`, and status `[PE,4]`.
- `reference.py:253-270` checks unchanged input bytes and probe inputs, then completion/phase, PE ranks, row ownership and ELL-slot counts before numerical comparisons. It requires bitwise gathered owner words on every PE, checks Ap against ordered FP32 and uploaded-matrix FP64 tolerances, and requires bitwise local-plus-mesh dot agreement using the captured, separately qualified Ap. It does not call a tolerance-based Ap check bitwise equality.
- `run_campaign.py:53-113` binds the four operation labels and exact package/SDK identities, compiles only the declared geometries, requires 105/35 PE ELFs, records section inventory, and invokes only the probe driver once per geometry. It stops on a failed command/validation without a retry loop and checks compiled-file preservation after the runtime's narrowly allowed generated-file additions. Full-solver exports exist in the compiled source, but this driver has no full-solver launch.

Limits and deferred gates:

1. Compiler syntax, code generation, resource fit and actual H2D/D2H behavior still require the separately authorized probe operation. The campaign records allocated low-address sections; it does not establish a stack bound or hardware-memory safety from those section totals alone.
2. This probe uses both RHSs active. It does not exercise inactive masking, reliable residual replacement, trace capacity, one-update termination or full-solver error branches. The checklist boxes above remain requirements for the appropriate later gate, not a claim that every item passed this probe review.
3. The distinct vector `[i,-i/2]` detects ownership/RHS/row-copy mistakes and the dot is checked against the exact specified reduction order. It is not a deliberate cancellation case proving that every alternative summation order is distinguishable. The isolated cancellation tests described above remain useful for a later diagnostic scope; they are not added to this campaign.
4. The probe gathers only its finite synthetic vector. Signed-zero preservation is qualified at the prelaunch input echo; arbitrary-bit ADD-gather behavior is not claimed. The existing ADD interpretation of predictor negative zero remains part of the later solver reference.
5. **Full-solver qualification remains paused.** The root/host reviewer reported that the R=3 host trajectory reaches KKT residual approximately `5.5233e-6`, above the unchanged `5e-6` gate. This review does not reclassify that trajectory as a pass, relax that threshold or authorize a full solve. Probe success would qualify the bounded transfer/kernel operations only.
