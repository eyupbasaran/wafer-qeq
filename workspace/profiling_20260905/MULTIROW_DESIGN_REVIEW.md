# Three rows per PE: implementation design review

Date: 2026-09-05. Status: design only. No compiler, simulator, VM access, or scientific experiment was performed for this review. Existing source and evidence were read without modification.

## Recommended first implementation

Build a new control-only kernel with 35 PEs on a 7-by-5 rectangle, three consecutive original atom rows per PE, and the existing 210-lane ADD-AllReduce vector gather. Keep the fused two-RHS ELL arithmetic, Jacobi preconditioner, stopping rules, reliable refreshes, final residual and charge checks. Use the qualified vector-fill implementation consistently in the new multirow source and its one-row control. After this works, introduce a sparse halo at the same ownership and geometry; overlap is a separate subsequent change.

The 7-by-5 shape is a compact starting choice, not a measured optimum. This is an ownership and granularity experiment. It changes the number of PEs, collective topology, local arithmetic load and scalar summation grouping together. A comparison with 105 PEs therefore measures time to the same validated solution, not a pure communication-route effect.

**Preserving the same PCG rules does not guarantee the old bitwise trajectory.** Summing three local contributions before a 35-PE reduction changes floating-point parenthesization from the 105-PE control. Exact historical stopping updates and bitwise final results must be checked and reported, not assumed. The later 35-PE full-gather/halo comparison can have a much stronger same-work requirement because it can share the new scalar reduction arithmetic.

## Evidence used

Paths below are relative to `C:/Users/eyupa/Documents/Cerebras 2/profiling_20260905`.

| Input | Relevant contents |
|---|---|
| `package-v1/repo/experiments/006_cho105_sparse_wse/pe_m3_pcg_full_solve.csl` | Single-row state, ordered ELL SpMV, 210-lane gathers, packed scalar reductions, audit traces |
| `package-v1/repo/experiments/006_cho105_sparse_wse/layout_m3_pcg_full_solve.csl` | Hard-coded 105 PEs, 15-by-7 layout, resource ownership and exports |
| `package-v1/repo/experiments/006_cho105_sparse_wse/run_m3_pcg_full_solve.py` and `run_m1.py` | Fixed host shapes, H2D/D2H helpers, validation, timestamp correction |
| `package-v1/repo/experiments/006_cho105_sparse_wse/M3_PCG_FULL_SOLVE_ABI.md` | Exact science, stopping, trace and timing contract |
| `zero_fill_v1/generated-v1/pe_m3_pcg_full_solve_allbuffers.csl` | Synchronous vector-buffer and scalar-buffer zero fills |
| `partition-audit-v1/audit-v1.json` and `.md` | Frame-zero graph, ownership maps and logical halo metrics |

Read-source SHA-256 values:

- Frozen PE source: `d96bc008ad785034f5c9f78572afd0778fb7b016173e844b1ab7e476b0ab5411`.
- Frozen layout: `a0c01b2e7f121e9d50006b68a97a493bb69bb28b38185b060144b3a471ad41a9`.
- Partition audit JSON: `f2587f04ff81bfc30cd802de0c8c16cfd64ccdaa6f629f6ee130677c18779f27`.

The partition audit gives an important limit on the overlap hypothesis. Identity ordering at 35 PEs has 184 local off-diagonal nonzeros out of 4,134, and 289 local nonzeros including the 105 diagonals out of 4,239 total. Every owned row still needs remote values. The PE mean/max remote-owner count is 19.43/32; distinct required remote vector indices have mean/max 46.94/84. Total owned row nonzeros have max/mean 196/121.11, a 1.618 imbalance factor. Three rows per PE creates only 6.82% local nonzero work on this graph, so a large overlap improvement is not an established expectation.

## Ownership, permutation and frozen input

First arm uses identity ordering. With `R=3`, `P=35`, `W=7`, `H=5`:

```text
pe_rank       = py * W + px
local_row     = 0, 1, 2
global_row    = R * pe_rank + local_row
owner(i)      = floor(i / R)
local_slot(i) = i mod R
PE(owner)     = (owner mod W, floor(owner / W))
```

Retain all 105 atoms, both source RHS vectors, both source initial predictors, exact FP32 input bits and the original ordered ELL slots. Group existing rows; do not regenerate chemistry. In particular, retain frame-zero zero-valued entries occupying the frozen 16-frame union ELL structure. The audit's 4,134 nonzero off-diagonal entries differs from the 4,148 union slots. Dropping those 14 slots or sorting columns would add another arithmetic/storage change.

No RCM in the first device arm. A later permutation uses `perm[new]=old`, `H_new=Pi H_old Pi^T`, `b_new=Pi b_old`, and `x_new=Pi x_old`; undo it before chemistry validation. Preserve each original row's ELL slot order while remapping column IDs if testing ownership alone. Reordering values within a row is a distinct summation-order change. At 35 PEs the audit's RCM demand is 1,665 remote entries versus identity's 1,643, although its maximum per-destination demand falls from 84 to 72; there is no clear graph-only winner.

## Kernel and compile changes

Introduce `ROWS_PER_PE=3`, retain `N=105`, and distinguish atom index from PE rank everywhere. Replace the assertion `width*height == N` with `width*height*ROWS_PER_PE == N`, and explicitly restrict the first new arm to 7-by-5, three rows per PE. Retain `MAX_DEGREE=66`, `REPLACE_INTERVAL=8`, and `MAX_GATHER_RECORDS=128`. The denominator guard's `N` remains the number of atoms (105), not 35.

Create new layout/kernel/runner files with a versioned ABI. Do not overwrite the frozen M3 files or relabel old output artifacts. The simplest initial kernel exports only the full-gather solve and diagnostic entrypoints. The old exact route assumes one owner atom per PE and uses `width`-word row segments: changing only the compile assertion would silently make that route wrong. Do not expose an executable exact-route entrypoint until it has been redesigned for multiple rows.

Use flattened local arrays, with `v[2*l + rhs]` for the two RHS entries of row `l`, and `a[l*MAX_DEGREE + slot]` for ELL data:

| State | Old length per PE | New length per PE |
|---|---:|---:|
| `diag`, `row_length`, `q_local` | 1 | 3 |
| `columns`, `values` | 66 | 198 |
| `rhs_local`, `x_local`, `r_local`, `z_local`, `p_local`, `ap_local`, `fresh_r_local` | 2 | 6 |
| `inverse_diagonal` | 1 | 3 |
| `global_vector` | 210 | 210 |
| `collective`, `metrics`, `diagnostics`, `stats` | 16, 16, 12, 8 | unchanged, replicated across 35 PEs |
| `p_trace`, `ap_trace` | 256 each | 768 each |
| `active_trace` | 128 | 128, one globally agreed RHS mask per event |
| `gather_trace_words` | 768 u16 | 768 u16, one PE interval per event |

Keep per-PE completion metadata separate from per-row inputs. For example, retain `status[4]` with a versioned meaning `[completion, pe_rank, total_owned_ELL_slots, final_phase]`, and export `row_ids[3]` plus `row_length[3]` for independent ownership validation. Never reuse the old single-row status validator for this ABI.

`fused_spmv()` loops over the three local rows. For each row it starts with `diag[l]*global_vector[g]` and traverses the original ELL slots in their original order for both RHSs. The two RHSs remain independent PCG solves that share a row traversal; do not introduce block CG or a different preconditioner.

Both `gather_x()` and `gather_p()` clear all 210 lanes using the same qualified fill primitive, then insert six uniquely owned values at `g` and `N+g`. A single 210-lane AllReduce completes the gather. Inactive `p` entries remain raw positive zero for all three rows. Retain the ADD-based `x` gather, including its existing signed-zero behavior for the source predictors.

Every scalar-preparation function must accumulate contributions over all three rows before one existing collective. This includes RHS norms, recursive/fresh residual norms, `r*z`, `p*Ap`, sum(s), sum(t), sum(abs(t)), and final charge. Preserve the existing lane counts and phase transitions. Flags represent an OR over all owned rows, followed by the existing global flag reduction. Check both individual terms and the running FP32 local sum for nonfinite values; overflow in the local sum is a new case. Do not run one complete solver or one scalar collective per local row.

The two global active flags, alpha/beta/rho scalars, synchronized iteration counter, refresh decisions and failure statuses remain shared by all local rows and replicated across PEs. All updates, zeroing of inactive directions, charge reconstruction and failure cleanup must loop over the three row states. Do not deactivate one row independently.

The larger `p/ap` traces consume 6,144 bytes together; gather timestamps consume 1,536 bytes; active masks consume 512 bytes; ELL values/indices consume 1,584 bytes. These are static-array estimates, not a memory qualification. Inspect the compiled ELF's code, stack, SDK buffers, descriptors and actual PE SRAM use before launching; array estimates alone cannot establish fit.

## Host packing, trace reconstruction and numerical checks

Use explicit host dimensions `(height=5, width=7, local_length)` and retain the SDK column-major transfer convention. Existing `run_m1._copy_h2d`, `_copy_d2h`, `_reshape` and its timing helper close over 15-by-7 constants, so importing them unchanged is unsafe. Provide new dimension-parameterized helpers and verify transfer-layout round trips independently.

Canonical science arrays remain `(105,2)` and `(105,)`. Wire arrays contain three rows per PE. For event `k`, define `trace_index = (k*R + l)*2 + rhs`; reconstruct `(105,128,2)` by `global_row=R*pe_rank+l`. Keep physical timestamps as `(35,128,6)` and masks as `(35,128)`; duplicating them onto atoms is a presentation convenience, not 105 independent timings. Unused trace slots remain zero and capacity/overflow checks remain in force.

Preserve the frozen request: max updates 128, FP32 `rtol=1e-5`, `atol=1e-7`, total charge 0, refresh interval 8, and the source predictors. Retain all existing final true-residual and chemistry accuracy gates, including independent FP64 KKT validation. Do not require final charges to match across mappings as raw bits unless they actually do.

Validation sequence for a future implementation:

1. Offline packing: every atom appears once; every diagonal, RHS, predictor and ELL slot reconstructs bitwise in original atom order. Verify shape/dtype and source hashes.
2. A one-row build of the new control on 15-by-7 must reproduce the qualified one-row scientific output and trace semantics. Treat compiler-layout timing changes as measured overhead, not assumed zero.
3. Three-row gather diagnostic: reconstruct the gathered vectors and verify unique insertion, raw active-zero handling and source signed-zero behavior.
4. Three-row one-update diagnostic: reconstruct every `Ap` from traced owner values using the preserved ordered FP32 row traversal, then check scalar contributions and updates. The host oracle must model the new local three-term sums and the actual 7-by-5 collective order when asserting bitwise scalar agreement; a generic `numpy.sum` is not that oracle.
5. Full solve: same acceptance thresholds and failure semantics, valid masks/traces/refresh logic, finite output, independent fresh residual and KKT/charge checks, repeatability. Record differences from historical `[43,41,43,0,0,0,6,7]` rather than modifying the old gate to pretend it applies unchanged.

A different validated iteration path is acceptable for a clearly identified mapping/time-to-accuracy result, but cannot be advertised as an identical-work speedup. If identical stopping updates are required for the primary comparison, differing runs fail that comparison. Artificially fixing 43 iterations or loosening tolerances would not solve this issue. Emulating the entire historical scalar reduction order is possible as a separate diagnostic design, but it is additional work and can obscure the performance of the natural multirow mapping.

## Sparse halo after the control

Compare full gather and halo on the same 35-PE image, same identity ownership, same scalar sum order, same ELL slot order and same optimized fill policy. Change only `gather_p` initially; keep initial/replacement/final `gather_x` operations unchanged to isolate the new path and retain the established predictor treatment.

Generate each destination PE's remote atom-index set from the union ELL columns of its three rows, excluding locally owned indices. Deduplicate an atom used by multiple local rows. Invert this into a send list keyed by source/destination PE, with deterministic atom order. A source owns at most three atoms, so each source/destination packet carries at most six FP32 values for the two RHSs. Include both lanes on every event even after one RHS becomes inactive.

For the first halo implementation, keep `global_vector[210]` as a destination staging buffer: fill the six local entries, scatter each received remote pair to its original `g` and `N+g` locations, and invoke the unchanged ordered SpMV after all required sends/receives have completed. Unused global entries may remain zero. This isolates communication without immediately introducing compressed-column lookup or reordering the arithmetic. Halo completeness must cover every ELL slot that is traversed, including zero-valued union slots, until an explicit zero-slot-elimination experiment is made.

Use fixed point-to-point routes with documented link directions, endpoint schedules, queue/DSR/microthread ownership and a proof that the forwarding/buffer dependency graph cannot deadlock. A logical remote owner can be several physical hops away; the audit's neighbor count is not a list of adjacent mesh PEs. Start with a conservative deterministic schedule, qualify endpoints and forwarding on known vectors, and measure its startup/packing cost. Do not transplant the old allgather route and label it sparse without destination pruning. The actual schedule/resource review is a prerequisite to implementing this stage, not supplied by the graph audit.

For frame-zero nonzero demand the audit counts 3,286 delivered remote words for two RHSs, compared with 7,140 remote destination words for complete-vector replication across 35 owners (`2*35*(105-3)`). These counts exclude routing, intermediate forwarding, control, source reads, padding and the extra union-slot requirements. They are payload opportunities, not a predicted cycle speedup or word-hop measurement.

First require the halo and its same-image 35-PE full-gather control to match complete science, ordered `Ap` traces, stopping and refresh decisions, with signed-zero exceptions handled explicitly. Only then consider local-block/remote-block overlap. Computing separate local and remote partial sums changes the row accumulation order; preserve slot order by precomputing terms and combining them in order, or declare and independently validate that new numerical change. Given only 289 local nonzeros and no interior rows, this tiny case offers limited local work to hide the halo.

## Timing fairness and decision rule

Use the same compiler/SDK/target and an identified qualified zero-fill parent. Collect uninstrumented whole-solve timings as primary results and matched instrumented builds for phase explanation. Preserve the existing device start/end meaning, including validation, initialization, updates, refreshes, mandatory final residual and charge checks. H2D/D2H, compiler/startup and host checks stay outside that interval and remain separately disclosed. Recalculate cross-PE timestamp correction with 7-by-5 coordinates; never use the old 15-by-7 correction.

The first 105-to-35 comparison must report PE count, local work, iteration/refresh counts, gather/scalar counts, maximum PE load, memory and total solver cycles. A gain can arise from fewer reduction participants or lower per-PE overhead even if SpMV becomes slower. The subsequent 35-PE full-gather/halo pair includes zero fill, packing, transport, unpacking, trace handling and completion in the full solve; nested transport timing alone is insufficient. Keep fresh processes, repeat determinism checks and counterbalance arms as in the established workflow.

Continue to sparse halo only after the multirow control satisfies the numerical contract and its profile shows enough avoidable gather cost to justify that work. Do not claim a general SDK SpMV comparison: this control is still our QEq arithmetic using a vendored SDK AllReduce, and the SDK stencil is not a generic sparse-matrix baseline. A slowdown at three rows per PE is useful evidence about this granularity, not proof that multiple rows per PE cannot help larger systems.
