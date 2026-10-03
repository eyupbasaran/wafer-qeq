# Reproduction entry points for the CPU/MD result

This directory is a complete local research increment, not a ready-to-install
OpenMM distribution. The measured Linux builds were assembled from compatible
pinned objects. A clean full-tree build, a second host and an external replay
are not claimed. Historical failures and failed preparations remain evidence.

## Minimal scientific changes

Start from OpenMM revision `b399af4725573963b46d6c1083fdcf7a37615857`.
The patch manifests specify both input and output source hashes.

| Measurement | Common patches | Optimized arm only | Runtime setting |
|---|---|---|---|
| Instrumented one-thread solves | `01-instrumented-accurate-control.patch` | `02-exact-zero-work.patch` | CPU1/PME1 |
| Fixed-thread reproducibility | 01, then `03-deterministic-direct-derivatives.patch` | 02 | CPU4/PME4, `DeterministicForces=true` |
| Primary continuous MD | 01, then `04-no-hot-path-tracing.patch` | 02 | CPU1/PME1 |

Patches 01–03 are in `research-patches-v1/`. Patch 04 is in
`research-no-trace-patch-v1/`. Patch 03 plus patch 04 was not the measured
continuous-MD configuration. Do not mix these modes or infer an unmeasured
combined configuration from their independent results.

01 includes the same non-electrode scatter safety prerequisite in both arms.
The speedup attributed to 02 is not attributed to that common guard, a changed
tolerance, a different PME grid or removal of genuine residual checks.

## What exactly was timed

`production_md_protocol_v1.json`, its observer correction v2, and the smaller
`mobile_1ps_protocol_v1.json` define the primary moving-electrode MD experiments.
`saline_protocol_v1.json` and `uniform_metal_protocol_v1.json` add composition
and electrode-parameter regimes. Each uses the same pair of no-trace binaries.

The continuous bracket begins at `integrator.step(steps)` and ends at the
immediate charge return. The initial solve, construction, endpoint native
readbacks and serialization are excluded. All internal true native gates
remain active. External initial/final observations do not constitute an
independent observation of every intermediate step.

`practical_comparison_protocol_v1.json` instead compares three exposed frames
with both an accurate homogeneous control and official CG at the previously
accepted internal tolerance 2.5e-5. The *outer* acceptance threshold remains
stored-float32 1e-4 for every method. Its timing includes separately reported
external native acceptance. It is not an MD timing or held-out method search.
Only terminal comparison records establish completion; a protocol alone does
not establish an outcome.

## Source and binary provenance

- `cpu-build-v2-capture/files/`: original CPU source, compile commands and
  retained original/fixed linked plugins; explicitly omitted intermediate
  objects remain indexed in transport records.
- `cpu-production-md-build-v1-capture/files/build.json`: final matched compile
  and link commands, source hash and both CPU/PME hashes. C++ optimization uses
  `-O3 -fno-fast-math -ffp-contract=off` for the changed objects.
- `plugin-neutral-observer-build-v1-capture/files/`: selected-CPU native
  gradient observer, build record and linked observer. The older observer's
  dependency could load a second CPU plugin and caused a preserved crash;
  do not substitute it into the continuous-MD measurements.
- `production_md_worker.py` plus its v2 wrapper: frozen timed worker and
  separately recorded library-loading correction. The recurrence, force field
  and timing bracket did not change in that correction.
- Each `*-capture/files/summary.json` and sibling endpoint archive: the actual
  run, binary identifiers, times, model hashes and retained numerical outputs.
  `retrieval.json` records transferred-byte hashes, not scientific acceptance.

Native CPU gradients are not silently replaced by Reference gradients. A
selected library is loaded once per fresh process, and the observer checks
symbol ownership and unchanged charge words. Timing comparisons must retain
that operator distinction, each method's own charge history and all failed arms.

## Inputs and regeneration limits

The full archive contains retained input frames and the saved prepared systems
for the salt and uniform-electrode experiments. Their preparation receipts
bind the system XML, positions and parameter/substitution records. The registered
uniform protocol's compact phrase `1281fs` denotes **128 one-fs preparation
steps**, as implemented by `prepare_uniform_metal.py`; it does not denote 1,281
steps. The frozen protocol itself has not been rewritten after execution.

The workers encode the original `/run/qeq-openmm-20261003-v2` namespace and
versioned dependencies. Those paths must be mapped deliberately when porting
the artifact to an isolated Linux environment. The root SSH/VM controllers are
historical orchestration records, not commands for reviewers to run: they
target a pinned private machine and expired time/resource contracts.

No speedup is inferred merely from applying a patch or matching a hash. A new
host/build requires a new bounded execution record, the same native acceptance
classification and a clearly identified timing boundary. The current evidence
does not claim portable clean-build qualification, equilibrium material
properties, GPU/WSE performance or superiority over every constant-potential
implementation.
