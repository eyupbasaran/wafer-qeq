# Matched raw transition timeline: profiling continuation

Scope approved by the user's 9 September continuation: finish profiling first;
the subsequent 48-hour paper-readiness effort has not started. All historical
evidence, source trees, report and presentation versions remain unchanged.

## Question and completion criterion

Identify which solver macro-regions explain R3's longer solve on the frozen
CHO105 frame-zero problem. A useful complete macro-profile must partition each
PE's whole duration, reproduce both geometries, pass all unchanged scientific
checks and meet the predeclared instrumentation-overhead gates. It is not a
pure-network breakdown or a causal critical-path reconstruction.

The previous 800-region cumulative profiler costs about 19%. This campaign
uses 100 new raw timestamp calls at source-level transition entrypoints and
copies the existing whole-start/end words, yielding 102 points and 101 exclusive
intervals. All interval subtraction and aggregation occur on the host.

## Exact experiment

- Four builds, in order: r1-off, r3-off, r3-on, r1-on.
- Eight simulator captures: 0-r1-off, 1-r3-off, 2-r3-on, 3-r1-on,
  4-r1-on, 5-r3-on, 6-r3-off, 7-r1-off.
- Both fresh OFF captures must pass before any ON capture.
- R1 owns one row per PE on 15x7; R3 owns three rows per PE on 7x5.
- Fixed H, identity ownership, two RHSs, full-vector ADD-AllReduce, FP32/Jacobi,
  rtol=5e-6, atol=1e-7, maximum128 updates, refresh interval8, total charge0.
- Same-geometry historical anchors are 832,521 and 988,488 cycles; no original
  scientific computation, guard, scalar/vector collective or trace is removed.
- Authenticate frozen package/evidence/helpers; validate all22 non-timing
  scientific fields bitwise, full host-reference/chemistry gates and46 updates.
- Parse all compute ELFs for allocated-section fit/nonoverlap below48KiB before
  runtime. Only the three authenticated same-geometry SDK support ELFs may be
  added on first load; later postload inventories must match exactly.
- New remote namespace only: /home/ubuntu/qeq-raw-timeline-20260909-v1 on the
  already authorized ubuntu@13.48.56.68 host; crbrs.pem, ConnectionAttempts=1.
- No retry, cleanup, existing-path overwrite, broader science sweep, SDK baseline
  experiment, dataset acquisition or physical-device execution. A failed command
  stops the campaign and its evidence is preserved. A timeout terminates only
  the process group created for that command, including its own descendants.

## Raw timeline contract

Export phase_trace_words:uint16[102,3] and timeline_meta:uint32[4], 628 bytes/PE
plus small internal scratch/state. Metadata is [1,1,102,0] for successful ON;
OFF exports all-zero trace and [1,0,0,0]. Overflow invalidates timing evidence
without changing the scientific decisions. Sync/probe/one-update are inactive.

Ordered points: whole_start; initial_x; for each update1..46, p_update,
refresh_x at8/16/24/32/40/45/46, then direction for updates1..45;
final_x; whole_end. Regions by left point: setup1, initial_x1, p_update46,
refresh_x7, direction45, final_x1. The profile begins/ends at the identical raw
whole bounds. All101 intervals must be positive, contiguous and sum exactly
to PE-local whole time. Existing46 P-gathers must lie inside their matching
p_update macro-regions; this permits a same-capture additive subtraction only.

## Interpretation gates, fixed before measurement

1. Absolute OFF/original whole-envelope shift <=1% in both geometries.
2. Absolute ON/OFF whole-envelope shift <=5% in both geometries.
3. ON vs OFF change in R3-versus-R1 slowdown <=2 percentage points.
4. Exact within-arm science parity and normalized timing/profile repetitions.

Threshold comparisons use integer/rational arithmetic. Failure yields a
diagnostic-limited report, not a relaxed threshold or automatic replacement run.
No assumed timer cost is subtracted. Report category distributions per PE and
latest-finishing-PE/start-skew accounting; never sum maxima across PEs. Shares
are of the instrumented PE-local whole time, not automatically original time.

The macro-regions include arithmetic, control, audit and collective waiting.
R1/R3 local-SpMV attribution can be a subsequent separately reviewed raw probe
if these macro-regions leave the optimization decision unresolved. Do not join
different profiler modes into a literal100% decomposition.
