# Experiment 006: exact CHO105 sparse dual SpMV on WSE-3

This is the M0 correctness scaffold for WaferQEq. It maps one atom to each PE
on a 15 x 7 rectangle and evaluates both QEq matrix-vector products in one
row-local sparse pass. The M0 baseline compiled for WSE-3 and passed two
separate deterministic Cerebras SDK 2.10.0 Fabric Simulator replications. See
[RESULTS.md](RESULTS.md) for M0. M1 now adds a distributed fused two-RHS
Jacobi-PCG solve and has also passed twice. See [M1_RESULTS.md](M1_RESULTS.md),
[M1_DESIGN.md](M1_DESIGN.md), and [M1_ABI.md](M1_ABI.md). M2 adds a
single-loaded-program trajectory runner and has passed the full replicated
16-frame linear-extrapolation replay. See [M2_RESULTS.md](M2_RESULTS.md),
[M2_HOST_SIZING.md](M2_HOST_SIZING.md), and
[M2_DEVICE_PROTOCOL.md](M2_DEVICE_PROTOCOL.md). M3 now adds an exact 2-D
allgather-store gate and has reproduced all 210 vector slots bit for bit on
every PE in two simulator runs, plus a twice-replicated matched frozen-M1
allreduce control and equal-payload Hamiltonian snake. M3 Gate B has now also
replaced only `gather_p` in a matched one-update PCG diagnostic and passed two
paired replications. M3 Gate C carries the same substitution through the
complete frozen frame-zero solve and has also passed two paired replications.
M3 Gate D holds the exact-route traffic fixed and shows that batching the two
RHS transfers recovers most of the split-transfer penalty across three
counterbalanced blocks and nine simulator invocations.
See
[M3_ALLGATHER_GATE.md](M3_ALLGATHER_GATE.md),
[M3_ALLGATHER_ABI.md](M3_ALLGATHER_ABI.md), and
[M3_SNAKE_ABI.md](M3_SNAKE_ABI.md).  The three-arm result is in
[M3_EXCHANGE_COMPARISON.md](M3_EXCHANGE_COMPARISON.md), and the integrated
results are in [M3_PCG_ONE_UPDATE_RESULT.md](M3_PCG_ONE_UPDATE_RESULT.md) and
[M3_PCG_FULL_SOLVE_RESULT.md](M3_PCG_FULL_SOLVE_RESULT.md). The fixed-traffic
batching result is in
[M3_DUAL_RHS_BATCHING_RESULT.md](M3_DUAL_RHS_BATCHING_RESULT.md).

## Scientific payload

The input is the exact manifest-backed converted dataset at
`data/generated/lammps-reaxff-cho105-exact-v1`. It is loaded through
`waferqeq.load_chemistry_trajectory` and `lammps_export.load_source_evidence`;
both payload SHA-256 values are verified, and the manifest retains hashes for
all 16 raw source frames. The payload contains 105 atoms (H60/C25/O20).
Preprocessing constructs a fixed union topology across the trajectory:

- 2,074 undirected union edges and 2,061 intersection edges;
- maximum union degree 66;
- frame 0 has 2,067 off-diagonal entries;
- every union neighbor occupies a stable ELL slot, with a zero coefficient in
  frames where that edge is absent.

The v1 LAMMPS evidence convention is `H t = -1`. The host normalizes it to the
WaferQEq convention `H t = +1` by negating `b_t`, `t0`, and `t`. This sign change
is mathematical normalization, not a new solve; host validation checks that the
normalized final vector reproduces the normalized right-hand side.

The raw exports and exporter implementation remain GPL-separated. The kernel
never reparses the sibling repository at runtime.

## M0 architecture

Each PE owns one diagonal, one row length, up to 66 `(column,value)` ELL entries,
and the local `(s,t)` pair. The baseline first uses the official SDK allreduce
to sum zero-filled 210-element vectors, which replicates both global vectors on
all PEs. Each PE then performs its own fused dual sparse row product and a final
two-value allreduce checksum. This deliberately communication-heavy baseline is
a correctness and measurement anchor for later topology-aware neighbor exchange;
it is not presented as the final scalable algorithm.

The allreduce CSL in `third_party/cerebras_allreduce` is copied unmodified from
the Cerebras SDK examples v2.10.0 and retains its Apache-2.0 license. `NOTICE`
records the source paths and hashes.

## Host validation

From the `wafer-qeq` repository root:

```bash
python experiments/006_cho105_sparse_wse/validate_setup.py
python experiments/006_cho105_sparse_wse/run.py --prepare-only
pytest -q tests/test_experiment006_host.py
```

These checks parse the exact payload, pin its topology counts, verify the sign
normalization and float32 SpMV oracle, verify column-major packing, and check the
vendored source hashes. They do not execute CSL.

## Compile and simulate

In an SDK 2.10.0 environment with `cslc`, `cs_python`, and `CS_IP_ADDR` set:

```bash
cd experiments/006_cho105_sparse_wse
bash commands.sh
```

The compile uses a 22 x 9 fabric allocation with a 15 x 7 program rectangle at
offset `(4,1)`. A successful simulator run must satisfy all of the following:

1. every PE receives a bitwise-identical replicated `(s,t)` vector;
2. every local dual SpMV row matches the ordered float32 host oracle within the
   declared tolerance;
3. every PE receives the same two-value global checksum;
4. every PE reports completion, its expected rank, and its expected row length.

Those gates passed twice for frame 0. The measured region was 9,864 simulated
PE cycles in both runs and maximum device-versus-host SpMV error was zero. M1
retains this allreduce baseline as a correctness anchor.

## M1 diagnostic and full solve

`commands_m1.sh` compiles the frozen M1 ABI and runs the one-update diagnostic:

```bash
cd experiments/006_cho105_sparse_wse
OUT_DIR=out-cho105-m1 bash commands_m1.sh
```

After that diagnostic passes, launch the complete frame-zero solve from the
repository root:

```bash
cs_python experiments/006_cho105_sparse_wse/run_m1.py \
  --name experiments/006_cho105_sparse_wse/out-cho105-m1 \
  --dataset-dir data/generated/lammps-reaxff-cho105-exact-v1 \
  --timestep 0 --mode full --rtol 1e-5 --atol 1e-7 \
  --max-iterations 128 --replace-interval 8
```

Both frozen-source one-update runs returned the same 46,464-cycle region. Both
full runs returned the same solution, status, 41/43 RHS stop updates, and
1,185,126-cycle region while passing independent residual, charge, KKT, energy,
and dipole gates. M3 Gate B has since replaced only the one-update `gather_p`
operation with exact 2-D exchange without changing those update semantics. The
frozen M1 complete solve remains the historical allreduce anchor; M3 Gate C
now provides a separately instrumented, matched full-solve control/exact
comparison around the same solver semantics.

## M2 streamed trajectory

The gate-safe trajectory profile uses `rtol=2e-6`, `atol=1e-7`, a replacement
interval of eight, and at most 128 updates.  Run a consecutive prefix through
the already compiled M1 binary with:

```bash
cd experiments/006_cho105_sparse_wse
ARM=linear_extrapolated LAST_FRAME=2 OUT_DIR=out-cho105-m1-c \
  bash commands_m2.sh
```

The program remains loaded and the fixed union topology remains unchanged.
Frame-specific coefficients and RHSs are streamed.  The current linear
predictor is computed from preceding device outputs on the host and uploaded
outside the timestamped solve; only the `previous` arm can retain `x_local`
directly without a copy.  Instruction tracing is suppressed by default because
SDK 2.10 otherwise emits tens of gigabytes for this trajectory; set
`KEEP_SIMFAB_TRACE=1` only for an intentionally scoped diagnostic.

Two separate full replications of frames 0--15 returned byte-identical
scientific result records, auxiliary/charge sequences, and per-frame timestamp
cycles.  The replay used 331 synchronized updates, 330/313 individual RHS
updates, 60/50 refreshes, and 9,548,166 summed timestamped cycles while passing
every independent residual and chemistry gate.  This is not yet a measured
speedup versus a device cold control and is not an end-to-end resident-
predictor measurement.

## M3 exchange-only gates

`commands_m3_allgather.sh` compiles a communication-only WSE-3 program that
starts from the exact frame-zero Jacobi-PCG direction pair owned by each PE.
Fourteen horizontal pair stages and six vertical row-block stages materialize
the frozen M1 210-slot packing without payload arithmetic or a completion
allreduce.  The host validates all `105 * 210 = 22,050` output slots as raw
uint32 bits before accepting timing.

Two separate deterministic SDK 2.10 Fabric Simulator runs passed with
byte-identical scientific records and the same 6,888-cycle timestamp region.
The exact allgather routes 21,840 payload word-hops, 90.99% fewer than the
242,340 routed by M1's vendored allreduce for the same 210 lanes.  The matched
exchange-only allreduce control also passed twice and took 5,894 cycles: the
first exact schedule is therefore 994 cycles slower despite its lower payload
count.  This negative result is an implemented-path simulator comparison, not
payload-only latency or hardware performance.  The equal-payload Hamiltonian
snake also passed twice at 25,455 cycles, 3.696x the 2-D arm.  This isolates a
large schedule-shape effect at fixed logical traffic, while still combining
dependency depth, message granularity, task activation, and owner-index costs.
Sparse phase attribution and route optimization remain open; full-solve PCG
integration has now passed.

## M3 one-update PCG integration gate

The Gate B binary provides matched control and exact paths around the same
frozen frame-zero, one-update PCG diagnostic. Only the 210-lane `gather_p`
operation changes: the control retains the ADD allreduce and the exact arm uses
the accepted 2-D `mov32` route. Both paths export the gathered vector and the
complete recurrence state, and a nested timer measures only `gather_p` inside
the unchanged end-to-end update timer.

Two paired replications used four fresh Fabric Simulator invocations. Within
each pair, the control and exact arms were raw-bit identical across all 26,145
f32 and 1,260 u32 exported slots per arm, and both pairs reproduced those
scientific records. The control measured 46,632 end-to-end cycles and 5,935
nested-gather cycles; the exact arm measured 47,617 and 6,909 cycles. The exact
route therefore added 985 end-to-end cycles (2.112%) while reducing modeled
one-update communication from 512,376 to 291,876 payload word-hops, a 43.0348%
reduction. Its integrated 985-cycle penalty is within nine cycles of the
exchange-only 994-cycle penalty.

This closes the one-update integration gate but does not establish a speedup.
It covers one frame and one PCG update on the SDK 2.10 WSE-3 Fabric Simulator;
it is not a full QEq solve, trajectory result, or physical WSE-3 measurement.

## M3 full-solve PCG integration gate

Gate C uses one compiled image with matched control and exact paths for the
complete frozen frame-zero solve. Only each active `gather_p` changes; the nine
`gather_x` calls and all recurrence arithmetic remain unchanged. The
run observed 43 `gather_p` calls, 41/43 RHS stop updates, and six/seven residual
replacements in both arms.

Two paired replications used four fresh Fabric Simulator invocations. Within
each pair the compared final arrays and all 43 `p`/`Ap` iteration traces were
raw-bit identical between arms, and both pairs reproduced the same records.
Independent ordered sparse products had zero maximum error, the final fresh
residuals met their independently reconstructed thresholds, and the complete
chemistry gate matched the frozen M1 result. The control measured 1,196,301
full-solve cycles and 255,162 summed `gather_p` envelope cycles. The exact arm
measured 1,237,495 and 295,883 cycles, respectively. Thus exact exchange added
41,194 full-solve cycles (3.443%) while reducing the modeled communication from
13,343,702 to 3,862,202 payload word-hops, a 71.056% reduction.

The matched control includes Gate C's per-gather instrumentation, so the
1,185,126-cycle frozen M1 result is retained only as an external historical
anchor. Gate C is a negative speed result for CHO105 frame 0 under frozen
settings on the SDK 2.10 WSE-3 Fabric Simulator. It is not physical WSE-3
performance, a trajectory measurement, or a chemistry-general conclusion.
See [M3_PCG_FULL_SOLVE_RESULT.md](M3_PCG_FULL_SOLVE_RESULT.md) for the frozen
record and validation boundary.

## M3 dual-RHS transfer-batching gate

Gate D used one frozen 15-by-7 image and three matched full-solve arms: the ADD
allreduce control, separate exact transfers for the two RHS directions, and
one batched exact transfer. Three deterministic Latin-order blocks produced
nine fresh SDK 2.10 Fabric Simulator invocations. All arms reproduced the
complete scientific state bit for bit, passed the independent chemistry gates,
and observed exactly 43 `gather_p` events.

| Quantity | Control | Split exact | Batched exact | Batched - split |
|---|---:|---:|---:|---:|
| sum of 43 `gather_p` envelopes | 255,162 | 316,480 | 264,837 | -51,643 (-16.317935%) |
| full-solve timestamped cycles | 1,196,215 | 1,258,006 | 1,204,084 | -53,922 (-4.286307%) |
| modeled communication word-hops | 13,343,702 | 3,862,202 | 3,862,202 | 0 |

With the split arm as the denominator, batching recovered 84.221599% of its
61,318-cycle gather deficit versus control and 87.265136% of its 61,791-cycle
full-solve deficit. The batched arm nevertheless remained 9,675 gather cycles
and 7,869 full-solve cycles above control. Because the exact arms have the
same 3,862,202 modeled word-hops, Gate D is evidence that batching the DSD
transfers matters at fixed modeled traffic; it is not another traffic-volume
ablation.

This result is limited to fixed CHO105 frame 0 and one frozen solver/program
configuration on the SDK 2.10 WSE-3 Fabric Simulator. It is not a physical
WSE-3 measurement and makes no trajectory, rectangle/system scaling, energy,
or wall-clock claim. See
[M3_DUAL_RHS_BATCHING_RESULT.md](M3_DUAL_RHS_BATCHING_RESULT.md) for the sealed
record and validation contract.

## M3 Gate E-A reciprocal-geometry batching (pending execution)

Gate E-A freezes a finite six-cell rectangle/orientation ablation before any
new device timing is inspected. It keeps CHO105 frame 0, `N=105`, the solver,
and the control/split/batched implementations fixed while compiling
`3x35`, `35x3`, `5x21`, `21x5`, `7x15`, and `15x7` separately. Each geometry
has a preregistered ordered-f32 oracle because transposition changes scalar
reduction association and can change the PCG path.

The publication wrapper is deliberately gated:

1. compile and audit all six images;
2. materialize and reverify the pinned SDK's lazy runtime artifacts;
3. run 18 fresh timer-free correctness invocations (C/S/B per geometry) and
   require within-geometry scientific bitwise parity; then
4. only after every cell passes, execute the frozen 54-invocation retained
   schedule and regenerate every aggregate in a fresh process.

On the pinned remote SDK host, run from the repository root with a new results
directory:

```bash
RESULTS_DIR=results/m3-geometry-batching-campaign-v1 \
  bash experiments/006_cho105_sparse_wse/commands_m3_geometry_batching.sh
```

The wrapper takes a cooperative Fabric Simulator lock and refuses an existing
results root. An unrelated simulator process that does not use the same lock
must still be ruled out before launch. The primary endpoint is the maximum
across geometries of the median normalized gather contrast
`(gather_B - gather_S) / K`. A qualification failure aborts Gate E-A v1; a
retained timing-stability failure suppresses the affected timing inference as
inconclusive. Until the remote qualification and retained schedule finish,
Gate E-A has no result. See
[M3_GEOMETRY_BATCHING_ABI.md](M3_GEOMETRY_BATCHING_ABI.md) for the frozen claim
boundary and [m3_geometry_batching_schedule.json](m3_geometry_batching_schedule.json)
for the exact ledger.
