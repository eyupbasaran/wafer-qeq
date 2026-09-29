# M3 Gate B: same-image one-update PCG ABI

This image is a matched A/B test derived from the frozen M1 one-update
diagnostic.  `one_update_control()` retains M1's 210-lane zero-filled ADD
allreduce for `gather_p`; `one_update_exact()` substitutes the accepted 2-D
row/column allgather-store.  Both entrypoints share one compiled image, every
scalar reduction, ELL order, arithmetic instruction path after gather,
status, output, and end-to-end timer.

The mode is selected before `start_solve()` captures its start timestamp.
The legacy `one_update()` and `solve()` entrypoints select the ADD control, so
their communication semantics remain frozen M1.  The historical 46,464-cycle
M1 diagnostic is an external anchor, not the primary matched control.

## Compile and resource contract

`layout_m3_pcg_one_update.csl` uses the M1 parameters and compile geometry:

```text
width=15,height=7,N=105,MAX_DEGREE>=66,
REDUCE_COLOR_ID=8,REPLACE_INTERVAL>=0
```

The additional exact-path resources coexist with the frozen collective:

| Resource | Exact gather_p | Unchanged owner |
|---|---:|---|
| colors | 0--7 | color 8: vendored allreduce |
| task IDs | 14--16 | 17--20: allreduce; 21--23: memcpy |
| queues | 3--6 | 0/1: memcpy; 2: allreduce |
| DSR indices | send 2, receive 3 | 1: allreduce |
| output UT | 2 | no change to scalar-collective resources |

The exact payload uses only `mov32`: 14 row stages plus six column stages and
`21,840` source-counted f32 word-hops.  Both paths produce the same M1 packing:

```text
gathered_p[j]       = initial_direction_of_owner_j[0]
gathered_p[105 + j] = initial_direction_of_owner_j[1]
```

The main phase remains `PHASE_P_VECTOR`.  The control allreduce callback and
the exact exchange completion task both enter the same `finish_p_gather()`
function immediately before the unchanged ELL SpMV and pHp reduction.  The
exact path has no payload-completion allreduce or intermediate command-stream
unblock.

## Host-visible contract

Every frozen M1 buffer and entrypoint is preserved.  Three audit outputs and
two explicit A/B entrypoints are additive:

| Symbol | Local shape | Meaning after either one-update arm |
|---|---:|---|
| `z_local` | 2 x f32 | post-update preconditioned residual used in `p_next` |
| `gathered_p` | 210 x f32 | pre-update direction consumed by the ELL SpMV |
| `gather_time_words` | 6 x u16 | local gather start and end timestamp words |

`gathered_p` aliases the internal `global_vector`; no timed audit copy occurs.
The diagnostic leaves it untouched after `gather_p`, so it is valid for both
explicit arms.  It is defined only for the one-update gate because a full
`solve()` can reuse the internal storage.

`gather_time_words[0:3]` is captured after common zero-fill/owner placement and
immediately before the communication-mode branch.  Words `[3:6]` are captured
at the ADD callback or exact completion, immediately before
`prepare_php_scalars()`.  Both paths use the same timestamp/copy code.  The
original `time_words` continues to cover the complete one-update diagnostic.

The existing `status[4]`, `stats[8]`, `metrics[16]`, `diagnostics[12]`, and
completion meanings remain M1.  Successful diagnostic completion is still
completion `1`, RHS statuses `7/7`, Q status `5`, one synchronized update, and
final phase `15`.

## Required publication protocol

One publication result requires two matched pairs and four separate
`cs_python` arm invocations, all using one compiled tree:

```text
pair A: one_update_control, one_update_exact
pair B: one_update_control, one_update_exact
```

The wrapper assigns the exact invocation IDs `pair-a-control`, `pair-a-exact`,
`pair-b-control`, and `pair-b-exact`; aggregation requires all four unique
values.  A container-local PID is retained as a diagnostic but is not identity
evidence because Singularity may reuse it across separate invocations.

Each arm invocation receives the same frame-zero inputs and H2D order and owns
a fresh, initially empty artifact directory.  Its blocking sequence is:

1. H2D the M1 sparse rows, RHS, and initial `x_local`.
2. `enable_timer()`, `sync()`, and `reference_timestamps()`.
3. `one_update_control()` or `one_update_exact()`.
4. D2H and validate full per-PE `status`, replicated `stats`, and replicated
   `metrics` before any scientific payload is copied.
5. D2H the scientific arrays and raw timestamps, then independently validate
   the ordered-f32 oracle, historical M1 diagnostic anchors, and timestamp
   containment.
6. Only after those checks pass, exclusively create a lossless NPZ capture.

An arm child is only `capture-ready`; it cannot emit a publication-level
`passed` result.  A separate aggregate invocation loads all four NPZ files with
pickle disabled and distrusts their contents: it repeats shape, dtype, status,
stats, metrics, oracle, historical-anchor, and timestamp validation.

Within each pair, these rank-major arrays must be uint32-bitwise identical:

| Array | Logical shape |
|---|---:|
| `gathered_p` | `(105,210)` |
| `x`, `r`, `z`, `p_next`, `Ap` | `(105,2)` each |
| diagnostic `q` | `(105,)`, exact `+0.0` |
| `diagnostics` | `(105,12)` |
| `metrics` | `(105,16)` |
| `stats` | `(105,8)` u32 |
| `status` | `(105,4)` u32 |

This is 26,145 audited f32 slots and 1,260 audited u32 slots per arm.  The
first mismatch must identify rank/slot and both raw bit patterns.  Each arm's
full array manifest consists of dtype, logical shape, and SHA256.  Pair A and
pair B manifests must match within the same arm.  Corrected whole-update and
nested-gather cycle envelopes must also be identical between replications of
the same arm.

Raw timestamps are retained, but are not required to be byte-identical across
invocations.  For every PE, after the same reference correction used by the M1
driver, the aggregate must prove

```text
whole_start <= gather_start <= gather_end <= whole_end
```

and retain dtype/shape/SHA256 plus decoded extrema for `time_words(105,6)`,
`gather_time_words(105,6)`, and `time_ref(105,3)`.

The wrapper refuses existing build/result paths, suppresses simulator traces
unless explicitly opted in, and retains compile, SDK-hash, child, and
aggregate logs.  Every child pins the compiled-tree, source, input, observed
SDK-artifact, and simulator-artifact hashes; aggregation recomputes invariant
provenance and requires identical `simconfig.json` hashes before it can emit
the sole `status=passed` result.

The exact arm changes communication algorithm and includes its task schedule;
the result is not a pure network-latency measurement.  All timing remains a
Fabric Simulator result and cannot establish physical WSE-3 speedup.
