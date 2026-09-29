# M3 phase profiling design

This is a diagnostic extension of the measured M3 same-image full solver. Start
with `solve_control`; historical M1 is a correctness anchor and has a different
instrumentation footprint. Preserve the original PE, layout, ABI, wrappers, and
results. The generator writes a fresh directory exclusively and never overwrites
an earlier generated version.

## Generation and deployment interface

Run `build_instrumented_source.py --output-root <fresh-existing-parent/new-dir>`.
The output is two CSL sources, `profile_schema.json`, and `SOURCE_SHA256.json`.
Deploy the generated sources beside the original runtime dependencies, including
`third_party/cerebras_allreduce`. The layout compiles with the original M3
parameters plus `ENABLE_PROFILE:0` or `ENABLE_PROFILE:1` and
`MAX_PROFILE_EVENTS:1024`. Both variants export identical profiling buffers.

`profile_meta` is four uint32 words per PE: schema version, enabled flag, event
count, overflow flag. `profile_events` is 1024 records of five uint16 words per PE:
category, current solver phase, and the three little-endian timestamp words. The
record denotes the beginning of a category. Record k's exclusive interval ends at
record k+1. The final `done` record has zero attributed work. Initial and final
records reuse the existing `time_words` timestamps exactly. Unused records stay
zero. Profiling reset takes place before the measured whole-solve start.

There is 10 KiB additional event storage per PE at the default capacity, plus
small metadata and timer state. Compile output must confirm SRAM/code fit before
simulation. The default capacity is for the frozen 43-update experiment; an
arbitrary 128-update trajectory may overflow. Overflow sets a metadata flag but
does not change scientific arithmetic or solver control flow. Such a profile
must be rejected, never silently truncated into a result.

## Measurement boundaries

| Category | Source boundary in original PE |
|---|---|
| Setup and input validation | Existing start timestamp at line 1466 to first scalar launch |
| p buffer/audit preparation | `gather_p` entry at line 617 to existing gather start timestamp at 644 |
| p gather | Existing start at 644 to existing end at 449, including async tasks |
| x buffer preparation | `gather_x` entry at 323 to allreduce launch at 330 |
| x gather | Immediately before allreduce at 330 to callback entry at 1370 |
| Fused SpMV | `fused_spmv` entry at 308 through return to each of four callers |
| Scalar collectives | Immediately before each of nine scalar call sites to callback entry |
| Initialization arithmetic | After initial SpMV at 702 through initial scalar launch at 755 |
| Alpha / x / r update | `process_php_scalars` at 873 through residual scalar launch at 961 |
| Jacobi / rho preparation | `start_rho_reduction` at 661 through rho launch at 687 |
| Beta / direction update | `process_rho_scalars` at 1103 through direction flag launch at 1190 |
| Fresh residual arithmetic | After refresh SpMV at 1029 through launch at 1058 |
| Final residual arithmetic | After final SpMV at 1229 through launch at 1268 |
| Charge reconstruction | `process_final_scalars` and `process_charge_scalars`, excluding their collective |
| Other local work | Callback dispatch, convergence checks, trace bookkeeping, and other uncovered intervals |

The current M3 phase IDs are recorded with each marker, so scalar collective
time can be subdivided into validation, initialization, pHp, residual norm,
refresh norm, rho, direction flags, final sums, and charge validation. No new
collective, barrier, H2D operation, or science decision is inserted.

Marker cost is deliberately not subtracted using an invented constant. It is
charged to the interval that follows a marker and appears in instrumented solve
time. The SpMV category includes marker recording and return overhead. The
scalar/gather categories include the collective implementation and waiting for
other PEs, rather than only network transit. Both distinctions must remain in
the report.

## Host validation and reporting

Retain all original M3 status, trace, final residual, chemistry, and bitwise
validation. Additionally require profile metadata replicated across PEs, zero
overflow, supported category/phase IDs, count within capacity, zero unused
records, first timestamp equal to local whole start, final timestamp equal to
local whole end, and ordered timestamps within that interval. Decode the
existing 48-bit clock with the existing corrected reference. Require event IDs
and solver phase sequences equal across PEs for the frozen successful run.

The frozen path has 43 p gathers, 9 x gathers, 52 fused two-RHS SpMVs, and 181
scalar collectives: validation 1, initial 1, pHp 43, residual 43, refresh 7, rho
42, direction flags 42, final sums 1, charge sum 1. Validate these from the
recorded phase sequence as well as the original stats and path audit. These
counts imply 753 profiling records with this instrumentation map and 643 scalar
payload lanes, matching the original traffic ledger. Disabled profiling reports
`profile_meta = [1,0,0,0]` and a zero-filled event buffer.

For each PE, sum consecutive timestamp differences by category. This gives an
additive decomposition of that PE's local whole-solve duration. Report all PEs
and category min/median/mean/max, plus the breakdown on the PE with latest
corrected completion. That PE's start skew relative to earliest start explains
the difference between its local duration and the cross-PE whole envelope.
Cross-PE event envelopes and category maxima may overlap; do not add them to
construct a pie chart. Report launch skew/completion skew separately when useful.

Compare instrumentation-disabled and enabled builds with identical input bytes,
compiler settings, simulator options, and fresh processes in OFF/ON then ON/OFF
order. Preserve existing trace instrumentation in both. Require bitwise science
and trace equality, including stats `[43,41,43,0,0,0,6,7]`. Report whole-solve
cycle overhead explicitly. A substantial or nonuniform overhead requires a
coarser profile before using the phase fractions to choose an optimization.
The disabled generated image should also be checked against original M3
control, so code-generation effects are visible. Original and generated images
can have different instruction placement even when profiling is compiled off.
