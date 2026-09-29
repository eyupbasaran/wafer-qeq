# Control-only multirow source port

This is new, uncompiled source. No VM, SDK runtime, scientific run or hardware execution was used to create it. The original qualified files are preserved unchanged.

## Source provenance

Source files were read from `profiling_20260905/zero_fill_v1/package-v1/repo/experiments/006_cho105_sparse_wse/`:

- `pe_m3_pcg_full_solve_allbuffers.csl`, SHA-256 `f648c36d7ce3ec62d4eaa17f6d45e024846c1de059a2516a068a55a6f058502e`.
- `layout_m3_pcg_full_solve_allbuffers.csl`, SHA-256 `ccb213f05b9364ccd2988e4c636478543bcf9c24a957f1420393034b2e5dd991`.

The complete `profiling_20260905/MULTIROW_DESIGN_REVIEW.md` and multirow README were read before implementation. The following transformation ledger records the deliberate changes; it is not a claim of compilation or numerical qualification.

## Ownership and ABI

The layout admits only N=105, MAX_DEGREE=66, REPLACE_INTERVAL=8 and MAX_GATHER_RECORDS=128. R=ROWS_PER_PE is either 1 on a 15-by-7 rectangle or 3 on a 7-by-5 rectangle. PE rank is `py*width+px`; owned global row `l` is `R*rank+l`. The source initializes the exported `row_ids[R]` at each entrypoint.

Per-PE row fields are `diag[R]`, `row_length[R]`, `q_local[R]`, and `columns/values[R*MAX_DEGREE]`. Two-RHS fields are interleaved `[row0_s,row0_t,row1_s,row1_t,...]` with length `2*R`. ELL traversal starts at the diagonal product, then visits every stored union slot in its original order, including zero-valued frame-zero slots. Row lengths describe union ELL slots, not current-frame nonzeros.

The gathered vector remains RHS-major `[s_0,...,s_104,t_0,...,t_104]`. Both `gathered_p` and `global_vector` export pointers to this same buffer. Existing matrix, rhs, p and x pointers remain host-visible for echo checks. Probe does not modify those uploaded inputs.

Scalar metrics[16], diagnostics[12], stats[8], status[4] and active masks remain per PE. Status is `[completion, PE_rank, sum_owned_row_slots, final_phase]`; full-solver final phase is 15. The local p/Ap trace index is `(event*R+local_row)*2+rhs`; each trace has `2*R*128` values. Gather timestamps remain one interval per PE/event. The five-element path audit remains `[0, started, control_done, 0, overflow]`; the fourth slot is retained only as reserved ABI storage.

## Retained solver logic

The following functions were copied byte-for-byte apart from file newline handling: `abs_f32`, `is_finite_f32`, `zero_collective`, `process_residual_scalars`, `process_refresh_scalars`, `begin_next_direction_or_finish`, `start_final_residual`, `enable_timer`, `sync`, `reference_timestamps`.

Initial threshold/rho decisions, alpha and beta decisions, residual replacement cadence, global active masks, false-convergence checks, final fresh residual logic, charge reconstruction, denominator guard with N=105, completion codes and scalar AllReduce lane counts are retained. Global decisions clear every owned row when the original code cleared one row. No per-row convergence branching was added.

Local initial residual/Jacobi state, pHp, x/r updates, replacement residual, rho, direction updates, final residual and charge calculations now loop over owned rows. The scalar contribution fold seeds from local row 0 and adds rows 1 then 2 in FP32. R=1 therefore has no extra zero-seeded addition. Each individual term retains the original finite check. Newly introduced local running sums also have finite checks; their failure flags participate in the same global reduction before any shared branch. The Jacobi inverse is stored separately for each row.

The qualified synchronous `@fmovs` fills remain for the 210-word global vector and 16-word scalar buffer. `prepare_gather` is shared by solve x-gathers, masked p-gathers and the unmasked probe. The vendored AllReduce module, color 8, queue 2, DSR 1 and task IDs 17-20 remain; memcpy retains its existing resources.

## Removed path

All exact-gather parameters, colors, queue/DSR state, send/receive/stage tasks, topology routes and mode dispatch were removed. There is no exact entrypoint. Legacy ambiguous `solve` and `one_update` aliases were removed; exported solver entrypoints are `solve_control` and `one_update_control`. No new sparse halo communication or partition reordering is introduced in this port.

## Probe behavior

`probe_spmv()` initializes row identity, probe output and status. It validates local ELL bounds and finite diagonal/p/values without changing input arrays. Every PE enters the shared 210-word ADD gather; valid local ELL rows then use the same ordered fused SpMV. Each PE forms p*Ap per RHS and folds local rows from row 0, followed by the same two-word scalar ADD AllReduce. `probe_dot[2]` is returned on every PE. Success status is completion 2, phase 100.

Invalid local ELL metadata skips local SpMV to avoid out-of-bounds access. Invalid metadata, nonfinite products or nonfinite running sums inject a NaN marker into both scalar lanes before the two-word ADD reduction; completion is then 3 after the shared callback. This diagnostic failure handling is new. Probe does not use or initialize full-solver stats, path audit or timing outputs. It requires no timer-enable or synchronization entrypoint and supports no timing claim.

## Timing and qualification limits

Full-solver timestamps retain their logical start/end boundaries. Row-id/trace initialization is before the start timestamp; row-aware validation is inside it. Removal of unused exact code, changed loop code, extra finite checks, different PE counts, and changed code layout can change cycles even for R=1. Prior allbuffers wall-clock timing must not be relabeled as timing for this new source.

R=3 changes scalar reduction grouping and mesh geometry. Historical bitwise metrics, stopping counts and the 43-update trajectory are unsafe acceptance conditions for R=3. A topology-aware ordered FP32 reference and independent chemistry checks are required. R=1 should first reproduce the qualified numerical trajectory; that expectation is still untested here.

## Local source checks performed

- Balanced braces and 40 unique function names.
- No retained exact-route/mode/task symbols.
- No fixed single-row [0]/[1] access remains for row fields.
- Every exported pointer name appears in the layout ABI and vice versa (28 data exports).
- The ten retained functions listed above compared equal to their original bodies.

These checks do not establish CSL type correctness, link success, resource fit, device behavior, probe parity, full-solver parity or performance. Those remain subsequent qualification steps.
