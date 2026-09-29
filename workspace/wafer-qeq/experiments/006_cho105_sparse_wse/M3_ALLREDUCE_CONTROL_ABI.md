# M3 frozen-M1 allreduce exchange-control ABI

This exchange-only control isolates the communication performed by frozen M1
`gather_p`.  It uses the vendored SDK 2.10 allreduce layout and PE modules
without modification.

## Matched interface

The control matches the exact 2-D allgather-store gate in all host-facing data
shapes and vector placement:

| Symbol | Local shape | Direction | Meaning |
|---|---:|---|---|
| `local_pair` | 2 x f32 | H2D | exact frame-zero owner `(p_s,p_t)` |
| `global_vector` | 210 x f32 | D2H | `[p_s(:),p_t(:)]` on every PE |
| `status` | 8 x u32 | D2H | fail-closed completion record |
| `time_words` | 6 x u16 | D2H | local collective start/end timestamps |
| `time_ref` | 3 x u16 | D2H | pre-timing synchronization reference |

The input comes from the same `run_m3_allgather.frame_zero_direction()` host
oracle.  Its current hashes are:

- owner-major pairs:
  `420143da4762f69c5cdf4677c843a850cf0b87f373c96f6dab843d6815a424d4`;
- packed 210-vector:
  `a5c95e3397cda88a657dce1b2afce0abaa4a33b8c5d50b7aa9e626f7ba8b232a`.

The host validates all `105*210=22,050` output slots as uint32 bits.

## Frozen collective contract

The program imports exactly:

```text
third_party/cerebras_allreduce/layout.csl
third_party/cerebras_allreduce/pe.csl
```

with the M1 parameters: color 8, local task IDs 17--20, queue 2, DSR index 1,
width 15, and height 7.  `allreduce_exchange()` first zeroes 210 local lanes,
sets only `global_vector[rank]` and `global_vector[105+rank]`, then calls the
vendored ADD allreduce over all 210 lanes.

The pre-timing `sync()` uses the same collective route over one zero lane.
The exchange timestamp starts after local initialization and ends in the
vendored completion callback, after its row reduction, column reduction,
broadcast, teardown, and state transition.

## Status words

| Slot | Required value | Meaning |
|---:|---:|---|
| 0 | 1 | successful completion |
| 1 | `py*15+px` | row-major rank |
| 2 | 14 | row span |
| 3 | 6 | column span |
| 4 | 4 | final `PHASE_DONE` marker |
| 5 | 2 | input words per owner |
| 6 | 210 | output slots per PE |
| 7 | 1 | completion came from the vendored collective callback |

Slot 7 differs deliberately from the exact allgather gate's value zero.  The
allreduce payload operation itself supplies the device completion callback;
there is no separate completion collective.

## Runtime safety

Simulator traces are suppressed unless `--keep-simfab-trace` is requested.
The shell wrapper maps `KEEP_SIMFAB_TRACE=1` to that opt-in.  It refuses to
overwrite either compiled output or `RESULTS_DIR`.  It invokes `cs_python`
from the bound repository root and passes the new directory as
`--runtime-dir`.  The runner resolves the compiled artifact and loads the
dataset before changing directory immediately before `SdkRuntime`, keeping
`sim.log`, `simconfig.json`, and `sim_stats.json` isolated while preserving
SDK bind visibility.  `result.json` is created exclusively.
