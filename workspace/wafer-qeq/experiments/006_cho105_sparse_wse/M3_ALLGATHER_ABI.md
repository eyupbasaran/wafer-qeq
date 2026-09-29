# M3 exact 2-D allgather-store ABI

This is the exchange-only gate for the 15x7, 105-owner CHO frame-zero
direction.  It is deliberately separate from the frozen M1 solver ABI.

## Compile-time contract

`layout_m3_allgather.csl` requires:

- `width=15`, `height=7`, and `N=105`;
- WSE-3 target compilation;
- exchange colors 0 through 7 and `REDUCE_COLOR_ID=8`;
- memcpy queues 0/1, synchronization queue 2, and exchange queues 3--6;
- exchange local task IDs 14--16, vendored-allreduce IDs 17--20, and
  SDK-memcpy-reserved IDs 21--23.

The vendored M1 allreduce is called only by `sync()` before the timed region.
It does not carry the exchange payload and is not a completion barrier.

## Host-visible data

| Symbol | Local shape | Direction | Meaning |
|---|---:|---|---|
| `local_pair` | 2 x f32 | H2D | exact frame-zero `(p_s,p_t)` owned by this PE |
| `global_vector` | 210 x f32 | D2H | all owners in frozen M1 packing |
| `status` | 8 x u32 | D2H | fail-closed completion record |
| `time_words` | 6 x u16 | D2H | local exchange start/end timestamps |
| `time_ref` | 3 x u16 | D2H | synchronization timestamp reference |

For owner rank `j`, the required final placement on every PE is

```text
global_vector[j]       = local_pair_of_owner_j[0]
global_vector[105 + j] = local_pair_of_owner_j[1]
```

The host compares the uint32 representation of every one of the
`105 PEs * 210 slots = 22,050` returned f32 values.  There is no numerical
tolerance and no signed-zero normalization.

## Status words

The host must validate status before it copies or interprets
`global_vector`.

| Slot | Required value | Meaning |
|---:|---:|---|
| 0 | 1 | successful completion |
| 1 | `py*15+px` | row-major owner rank |
| 2 | 14 | completed horizontal stages |
| 3 | 6 | completed vertical stages |
| 4 | 4 | final `PHASE_DONE` marker |
| 5 | 2 | f32 words per owner |
| 6 | 210 | materialized slots per PE |
| 7 | 0 | no device completion allreduce |

The blocking `allgather` portal returns only after each PE has completed its
local receive state machine and unblocked its command stream.  A blocking host
launch therefore completes before D2H starts; it is not counted as an extra
payload collective.

## Entry points

The required host sequence is:

1. H2D `local_pair`.
2. `enable_timer()`.
3. `sync()`.
4. `reference_timestamps()`.
5. blocking `allgather()`.
6. D2H and validate `status`.
7. D2H and bitwise-validate `global_vector`.
8. D2H timestamps and compute the mesh timing envelope.

Only step 5 is inside the per-PE start/end timestamps.

Simulator instruction tracing is suppressed by default because a single trace
can grow to tens of gigabytes.  `--keep-simfab-trace` is the explicit opt-in,
and every result records the resulting `runtime.suppress_simfab_trace` value.
An `--output` path is opened exclusively; an existing result is never
overwritten.

`commands_m3_allgather.sh` also refuses an existing `RESULTS_DIR`.  It starts
`cs_python` from the bound repository root, then passes the fresh directory as
`--runtime-dir`; the runner resolves all inputs before changing directory so
`sim.log`, `simconfig.json`, and `sim_stats.json` stay isolated.  It requires
the exclusive `RESULTS_DIR/result.json` output.  `KEEP_SIMFAB_TRACE=1` is the
shell-level opt-in corresponding to `--keep-simfab-trace`.
