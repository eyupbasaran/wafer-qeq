# WaferQEq

WaferQEq is a simulator-first research project for charge equilibration on the
Cerebras WSE-3. The research target is a topology-aware, trajectory-coherent,
fused two-right-hand-side PCG solver for reactive force fields and charge-aware
machine-learned interatomic potentials.

## Current compiler direction

The acceptance-oriented contribution now under development is a certifying
compiler for persistent, source-specific, small-payload multicast on the WSE:
it jointly chooses multicast trees, causal co-packing, and recurring schedules,
then lowers them through one generic device contract and emits an independently
replayable legality certificate. QEq is the flagship repeated sparse workload,
not the sole novelty claim.

This direction is still pre-result. The outcome-free Experiment 017 causal
phase now has a complete 3,360-cell S/M/L plan, bounded campaign driver,
independent shard verifier, analytical fixed-state certifier, aggregate,
replay, package, and external-anchor source. The exact focused gate passes
154 tests, but no causal outcome has run and the package/anchor receipts are
absent. The causal closure is bound to Windows; Ubuntu remains the separate
CSL/Fabric qualification platform. Compiler-generated Experiment 017 CSL,
broad chemistry-derived evaluation, and physical WSE-3 validation remain
gated work. Fabric Simulator measurements are never described as hardware
throughput. See the
[current causal readiness checkpoint](docs/reproducibility/EXPERIMENT017_CAUSAL_PHASE3_READINESS_CHECKPOINT_V2_2026-07-27.md),
[custody owner packet](docs/reproducibility/EXPERIMENT017_CUSTODY_OWNER_PACKET_V1_2026-07-28.md),
[pre-outcome custody repair plan](docs/reproducibility/EXPERIMENT017_CUSTODY_REPAIR_PLAN_V1_2026-07-28.md),
[privacy and source-custody amendment v2](docs/reproducibility/EXPERIMENT017_PRIVACY_CUSTODY_AMENDMENT_V2_2026-07-28.md),
[acceptance scorecard](docs/paper/EXPERIMENT017_ACCEPTANCE_SCORECARD_V1_2026-07-27.md),
and [WSE-3 contract repair addendum](docs/hardware/EXPERIMENT017_WSE3_CONTRACT_REPAIR_ADDENDUM_V1_2026-07-27.md)
for the current claim boundaries and stop rules.

Repository validation is now split by source generation. The live
Experiment 017 successor tree is the default pytest lane; the six path-bound
E1/Experiment 010/012/013 modules run only inside a verified detached overlay
containing their exact predecessor source bytes. The validated matrix has no
test failures: 2,181 current-lane passes plus 66 historical-lane passes, with
33 Windows capability/manual-gate skips (2,280 merged cases; 2,247 passes).
Run both lanes with:

```text
python -I tools/run_source_test_matrix.py
```

See the
[historical replay overlay decision](docs/reproducibility/PRE_E17_SHARED_COMPILER_REPLAY_OVERLAY_V1_2026-07-27.md).
The two older rectilinear receipts now have complete byte-level custody for
all six differing historical compiler sources. The final
`a2_joint_optimizer.py` blob was recovered by a verified replay of 16
successful source-patch calls and is stored only as an extensionless
content-addressed object. This recovery does not add a third override to the
two-file historical-test overlay, does not itself demonstrate a rectilinear
receipt replay, authenticates neither a historical timestamp nor a
contemporaneous commit, and does not authorize the prospective causal package.

The project is intentionally staged. The current milestone includes an
independent FP64 oracle, a validated single-PE f32 kernel, a versioned
chemistry-trajectory schema, and a replicated ReaxFF-derived trajectory study
on the SDK 2.10 WSE-3 Fabric Simulator. It now also includes a replicated
105-PE sparse frame-zero QEq solve and a replicated one-update PCG exchange
ablation, followed by replicated matched full-solve exchange and dual-RHS
transfer-batching ablations. No hardware-performance or production ReaxFF
claim is made, and no force-field parameterization is distributed.

## C0 operator interchange

C0 is a synthetic-only, development-candidate interchange for sparse QEq
operator frames. Its bounded numerical qualification uses exact-real checks
and outward-rounded interval certificates; it is non-authoritative and is not
chemistry-source evidence, protocol activation, or a hardware result. The
derived logical demand graph is bound to the immutable current frame and its
validated adjacency.

See the
[normative C0 specification](docs/paper/C0_QEQ_OPERATOR_INTERCHANGE_V2_2026-07-26.md)
and [next-moves roadmap](docs/paper/NEXT_MOVES_EXECUTION_PLAN_2026-07-26.md)
for the contract, remaining gates, and claim boundaries.

The stable import boundary is `waferqeq_interchange`. It is isolated from the
historically sealed `waferqeq` package tree so the earlier Gate C/D/E source
closures remain byte-exact.

## Research hypothesis

Charge equilibration minimizes

```text
E(q) = chi^T q + 1/2 q^T H q
```

subject to total charge conservation:

```text
1^T q = Q.
```

The charge constraint leads to two linear solves with the same matrix. Across
an MD trajectory, the matrix and solutions also change smoothly. WaferQEq asks
whether a WSE-native implementation can exploit all three structures at once:

- a shared matrix traversal for two right-hand sides;
- fused topology-aware scalar reductions;
- warm starts and inertial predictors from preceding trajectory frames.

See [the research plan](docs/research-plan.md) and
[numerical contract](docs/numerical-contract.md) for the exact scope.

## Repository layout

```text
src/waferqeq/       FP64 oracles, fused PCG, chemistry ingestion, metrics
tests/              mathematical, invariance, solver, and failure tests
docs/               research plan, numerical contract, and claim boundaries
experiments/        staged CPU and Fabric Simulator experiments
data/               dataset provenance and snapshot-format documentation
evidence/            source-resident manifests and external-artifact index
.github/workflows/   public Linux source, symlink, and artifact CI contracts
```

## Quick start

Python 3.11 or newer is recommended.

```bash
python -m pip install -e ".[dev,formal]"
python -m pytest
python -m waferqeq --atoms 32 --frames 8
```

The exact hash-locked Ubuntu CI environment is documented separately in
[`requirements/README.md`](requirements/README.md); it is intentionally not
presented as the historical environment for earlier scientific evidence.

For an offline checkout with NumPy and pytest already installed, no package
installation is required:

```bash
python -m pytest
python run_reference.py --atoms 32 --frames 8
```

The benchmark prints cold-start and previous-frame-warm-start PCG iterations,
plus agreement with the independent dense KKT oracle.

## External research artifacts

Claim-critical chemistry and simulator artifacts that cannot yet be
distributed in Git are registered by exact size and SHA-256 in
[`evidence/artifact-index-v1.json`](evidence/artifact-index-v1.json). The
[artifact-index guide](docs/artifacts/ARTIFACT_INDEX_V1.md) documents strict
verification, local installation, the protected Linux CI lane, and known
coverage gaps.

Validate the source-resident index and verify an already installed object with:

```bash
python -m waferqeq_artifacts check-index \
  --index evidence/artifact-index-v1.json
python -m waferqeq_artifacts verify \
  --index evidence/artifact-index-v1.json \
  --root . \
  --artifact-id chemistry.lammps-reaxff-cho105-exact-v1
```

Both registered objects remain restricted and have no download URL. Automated
fetching therefore fails closed until redistribution and SDK/EULA reviews are
recorded. The index is `draft`; it does not replace the required Git tag and
external timestamp receipt.

## Current status

- [x] Strict, content-addressed CHO105 and Gate E artifact index/retriever.
- [x] Public Linux source-only, symlink, and malformed-artifact CI contracts.
- [x] Fail-closed third-party and release inventory.
- [x] Independent dense FP64 KKT oracle.
- [x] Direct two-RHS formulation cross-check.
- [x] Fused/batched two-RHS PCG baseline with independent convergence masks.
- [x] Deterministic QEq-shaped trajectory generator.
- [x] Mathematical and numerical regression tests.
- [x] Single-PE f32 CSL source, host validator, and deterministic case sweep.
- [x] Compile and execute experiment 001 on SDK 2.10 Fabric Simulator.
- [x] Measure cold, previous-frame, and extrapolated starts on the simulator.
- [x] Validate a pinned 16-frame LAMMPS/ReaxFF trajectory against FP64 KKT.
- [x] Replicate the chemistry trajectory study twice on Fabric Simulator.
- [x] Build a GPL-separated exact `fix qeq/reaxff/export` overlay.
- [x] Export, replay, and independently validate the full 105-atom CHO system.
- [x] Map exact CHO105 sparse dual SpMV across 105 PEs and reproduce it twice.
- [x] Solve exact CHO105 frame-zero QEq across 105 PEs and reproduce it twice.
- [x] Replay the first three CHO105 frames through one loaded program and
      reproduce the gate-safe linear-predictor result twice.
- [x] Replay all 16 CHO105 frames through one loaded program and reproduce the
      gate-safe linear-predictor result twice.
- [x] Reproduce the exact 210-slot two-vector exchange with a store-only 2-D
      allgather twice, bit for bit on all 105 PEs.
- [x] Measure and replicate a matched frozen-M1 allreduce-only exchange
      control.
- [x] Reproduce an equal-payload 104-stage Hamiltonian-snake exchange twice.
- [x] Replace only `gather_p` in the one-update PCG diagnostic and reproduce
      matched control and exact-exchange arms twice.
- [x] Carry the accepted exact exchange through the complete frame-zero PCG
      solve and reproduce matched control and exact-exchange arms twice.
- [x] Batch the two exact RHS transfers without changing modeled traffic and
      reproduce a counterbalanced three-arm, nine-invocation full-solve gate.
- [x] Qualify and retain the reciprocal-geometry batching gate over all six
      nondegenerate 105-PE rectangles.
- [ ] Run full CHO105 device predictor controls and time an on-PE predictor.
- [ ] Rectangle-wide fused reductions.
- [ ] Matrix-free, chemistry-derived QEq operator.
- [ ] WSE-3 hardware validation.

The first trajectory study found a 2.59x steady-state cycle speedup for a
resident preceding-frame solution versus cold starts on a generated 32-atom
sequence. See [experiment 004](experiments/004_trajectory_coherence/RESULTS.md)
for the protocol, correctness gates, and strict claim boundary.

The first chemistry-derived study used 16 consecutive frames of an official
LAMMPS/ReaxFF C5H12 example. Previous-frame reuse produced a 1.81x steady
simulator-cycle speedup, while two-frame linear extrapolation produced 2.57x;
two simulator runs were byte-identical. See
[experiment 005](experiments/005_reaxff_trajectory/RESULTS.md). These are
single-PE Fabric Simulator ratios, not WSE-3 hardware measurements.

The next chemistry-scale artifact captures the full official 105-atom CHO
system directly inside the pinned LAMMPS QEq fix. Its 16 frames are
byte-reproducible, the derived exporter is charge-byte-identical to the base
fix over a five-frame regression, and the converted source charges agree with
independent dense FP64 KKT solves within `3.92e-11 e`. The standard payload is
`105 x 16`; exact sparse state and predictor evidence live in a separate
checksummed sidecar. The first multi-PE target is a 15-by-7 sparse dual-SpMV
smoke test, one atom per PE. That M0 target now passes twice on the SDK 2.10
WSE-3 Fabric Simulator with zero host/device SpMV error and the same 9,864-cycle
timestamped kernel region. See
[experiment 006](experiments/006_cho105_sparse_wse/RESULTS.md). It is a
communication-heavy sparse-product baseline; M0 by itself is not a distributed
QEq solve or a hardware result.

Experiment 006 M1 now performs that distributed frame-zero solve. Two
frozen-binary runs reproduced 41/43 RHS stop updates and a 1,185,126-cycle
timestamped region. Independent validation found `7.6741e-05 e` maximum charge
error versus the f32-rounded KKT oracle, `1.4194e-06 e` neutrality error, and a
`3.8729e-06` scaled KKT backward error. See
[the M1 result](experiments/006_cho105_sparse_wse/M1_RESULTS.md). This remains a
Fabric Simulator result for one frame over a full-vector-allreduce baseline,
not WSE-3 hardware performance or a trajectory-scale result.

Experiment 006 M2 has now passed two separate full frames-0--15 replays at the
gate-safe `rtol=2e-6` setting.  Both runs reproduced 331 synchronized updates,
330/313 RHS updates, 60/50 refreshes, 9,548,166 timestamped simulator cycles,
and byte-identical scientific result and vector sequences while passing every
independent chemistry gate.  See
[the M2 result](experiments/006_cho105_sparse_wse/M2_RESULTS.md).  Operators are
still host-streamed and the linear predictor is host-computed outside timing,
so this is a trajectory-correctness gate rather than a device-control speedup,
end-to-end resident result, or hardware-performance result.

Experiment 006 M3 has also passed the communication-only Gate A.  Two separate
deterministic runs of the exact 2-D allgather reproduced every one of 22,050
returned f32 slots bit for bit and measured the same 6,888-cycle timestamped
region.  The exact payload is 21,840 word-hops versus 242,340 for the frozen
M1 allreduce route.  A matched allreduce-only control also passed twice at
5,894 cycles, so the first exact schedule is 994 cycles slower despite its
90.988% payload reduction.  This is evidence that source-counted payload
traffic alone does not predict implemented-path simulator latency.  The equal-
payload Hamiltonian snake then passed twice at 25,455 cycles, 3.696x the 2-D
arm, exposing a large schedule-shape effect at fixed logical traffic.  This is
not a hardware result, a pure path-diameter coefficient, or a rejection of
topology-aware exchange.  See
[the M3 comparison](experiments/006_cho105_sparse_wse/M3_EXCHANGE_COMPARISON.md).

M3 Gate B then integrated only that exact 2-D route in place of `gather_p`
inside a matched one-update PCG diagnostic. Two paired replications, four
fresh simulator invocations in total, were bitwise identical across all
26,145 exported f32 and 1,260 exported u32 slots per arm. The control measured
46,632 end-to-end update cycles, including 5,935 nested `gather_p` cycles; the
exact arm measured 47,617 and 6,909 cycles respectively. Thus the exact route
reduced modeled update communication from 512,376 to 291,876 payload word-
hops (43.0348%) while adding 985 end-to-end cycles (2.112%). The exchange-only
994-cycle penalty and integrated 985-cycle penalty agree to nine cycles. This
is a frame-zero, one-PCG-update Fabric Simulator ablation, not a complete-solve
speedup or physical WSE-3 measurement. See
[the M3 Gate B result](experiments/006_cho105_sparse_wse/M3_PCG_ONE_UPDATE_RESULT.md).

M3 Gate C then carried the same substitution through the complete frozen
frame-zero solve. Two paired replications, again four fresh simulator
invocations, preserved the complete compared scientific state bit for bit,
including all 43 gathered directions and independently reconstructed sparse
products. The matched control took 1,196,301 timestamped cycles and the exact
arm took 1,237,495: a 41,194-cycle (3.443%) penalty. The exact route reduced
modeled full-solve communication from 13,343,702 to 3,862,202 payload word-hops,
a 9,481,500-word-hop (71.056%) reduction. Both arms reproduced the frozen
41/43 RHS stop updates and passed the independent residual and chemistry gates.
This is a one-frame SDK 2.10 Fabric Simulator ablation, not a speedup, a
trajectory result, or physical WSE-3 performance. See
[the M3 Gate C result](experiments/006_cho105_sparse_wse/M3_PCG_FULL_SOLVE_RESULT.md).

M3 Gate D then isolated dual-RHS transfer batching at fixed exact-route
traffic. Three deterministic Latin-order blocks (nine fresh simulator
invocations) compared the allreduce control, separate exact RHS transfers,
and one batched exact transfer. The primary sum of 43 `gather_p` envelopes was
316,480 cycles for split exact transfer and 264,837 for batched transfer, a
51,643-cycle reduction (16.317935% with split as denominator). Full-solve
cycles fell from 1,258,006 to 1,204,084, a 53,922-cycle reduction (4.286307%).
Against the 255,162-gather/1,196,215-solve control, batching recovered
84.221599%/87.265136% of the split-control deficits but remained 9,675/7,869
cycles slower. Both exact arms model exactly 3,862,202 payload word-hops, so
this is fixed-traffic DSD-transfer batching evidence, not a traffic-reduction
result. Every arm passed bitwise scientific parity and independent chemistry
checks. The scope is one fixed CHO105 frame-zero solve on a 15-by-7 SDK 2.10
Fabric Simulator image; it makes no physical WSE-3, trajectory, scaling,
energy, or wall-clock claim. See
[the M3 Gate D result](experiments/006_cho105_sparse_wse/M3_DUAL_RHS_BATCHING_RESULT.md).

M3 Gate E-A then completed the same control/split/batched full-solve ablation
over all six nondegenerate oriented factor rectangles of 105: `3x35`, `35x3`,
`5x21`, `21x5`, `7x15`, and `15x7`. All six compile/resource audits, all 18
timer-free C/S/B qualification invocations, and all 54 retained invocations
passed. Batched exact transfer beat split exact transfer in every rectangle;
the preregistered worst endpoint was `-335` cycles per implemented gather on
`35x3`. Batched nevertheless remained slower than the SDK allreduce control
in every rectangle. This is finite CHO105 frame-zero geometry evidence on the
SDK 2.10 Fabric Simulator, not system-size, chemistry-family, trajectory,
asymptotic, or physical-WSE scaling. See the
[Gate E-A result](experiments/006_cho105_sparse_wse/M3_GEOMETRY_BATCHING_RESULT.md).

## Terminology discipline

The initial iterative algorithm is called **fused two-RHS PCG**. It shares a
matrix application while retaining independent scalar recurrences for the two
right-hand sides. It is not called block-PCG; true block-PCG requires 2-by-2
block recurrences and rank handling that are not implemented yet.

## License status

WaferQEq project-owned code is licensed under the
[Apache License 2.0](LICENSE). The owner has selected and cleared Apache-2.0
for original project code. This does not relicense data, third-party source,
compiler output, or other separately governed content.

Experiment 006 vendors unmodified official Cerebras SDK v2.10.0 allreduce CSL
under `experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce`. That
code is Apache-2.0 licensed, and its local `LICENSE` and `NOTICE` retain the
required provenance and source hashes. The
[third-party and release review](docs/reproducibility/THIRD_PARTY_AND_RELEASE_REVIEW.md)
records the immutable SDK-stencil provenance and the remaining LAMMPS-exporter,
chemistry, and Gate E boundaries. Development remains private for now; a
future public artifact is a separate release decision and remains blocked by
those unrelated third-party, data, repository, and artifact controls.
