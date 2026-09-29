# Checkpoint timeout: what the preserved evidence establishes

The full 3,000-row checkpoint probe exhausted its 7,200-second runtime budget.
Its first terminal readback did not return. The simulator log reached cycle
5,053,532 before forced termination. No numerical result was retrieved.

The previous successful ordinary two-update pilot used the same 50-by-30 grid,
five simulator threads and 1,658 simulated tiles. Its first terminal readback
also waited for the resident work: about 2,188.5 host seconds. Its whole session
ended naturally at simulator cycle 969,463. Consequently, waiting inside the
first readback does not identify a faulty input transfer.

These are different workloads. The ordinary pilot did not execute the native
canonical-Kahan Hq path. The current Hq implementation sends a sum/correction
packet serially through 50 column blocks in each 100-row band. Each nonzero
requires one checked scalar multiply and four checked scalar additions. There
are 1,259,670 nonzeros, averaging 41,989 along each of the 30 independent bands.
This serialization makes a long Hq stage plausible. A global cycle counter
does not demonstrate useful progress and does not establish a deadlock.

The earlier 192-row, 8-by-8 Hq qualification required 305,895 instrumented
cycles per call, including 290,930 between Q_READY and DONE. It used a different
matrix, geometry, packet size and observation contract. Extrapolating that
number into an expected full-solver latency would be unjustified.

## Minimal next diagnostic

Keep the scientific computation and input fixed. Add bounded, newline-flushed
simprint markers for root phases, H entry/exit, the Q_READY release, and the
terminal unblock. Add compute entry/exit markers at columns 0, 12, 25, 37 and
49 on every row band. This separates initial Hp, Hq gather, serial carry,
checkpoint arithmetic, restart and the next Hp without a full instruction trace.

The parser reports each row separately. Increasing carry-column markers would
establish observed progress over that interval. A last marker alone cannot
distinguish slow execution from a hang. Even complete markers establish only
control-flow observations; independent numerical readback validation remains
necessary. Instrumented cycle intervals are diagnostic observations, not an
uninstrumented solver-performance result.

No verified live-memory or pause/dump API was found in the retained local SDK
material. The retained simtracer filters apply after trace capture; they do not
bound trace acquisition. No unsupported SDK facility is required by this plan.

## Evidence paths

- `../checkpoint_probe_v1/runtime_control_v1/runtime-v1/retrieved/logs/runtime.status.json`
- `../checkpoint_probe_v1/runtime_control_v1/runtime-v1/retrieved/logs/runtime.stderr`
- `../checkpoint_probe_v1/runtime_control_v1/runtime-v1/retrieved/sim.log`
- `../checkpoint_probe_v1/candidate-full-v1/source/hypersparse_spmv/pe.csl`
- `../../continuation_research_20260916/simulator_speed_v1/runtime_compact_t5_v1/runtime-v1/retrieved/logs/runtime.stderr`
- `../../continuation_research_20260916/simulator_speed_v1/runtime_compact_t5_v1/runtime-v1/retrieved/sim.log`
- `../../continuation_research_20260911/native_kahan_hq_v2/RESULT.md`
- `../../cerebras-simtracer/README.md`

Read-only investigation; no new remote run, cleanup, or file overwrite was
performed while establishing these findings.
