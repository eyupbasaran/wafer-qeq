# WaferQEq research plan

## Core research claim

The intended contribution is not a generic linear solver port. It is a
topology-aware, trajectory-coherent QEq algorithm that jointly exploits:

1. two right-hand sides sharing one Hessian;
2. a global charge constraint;
3. smooth matrix and solution changes between MD frames;
4. a spatial atom-to-PE or atom-to-microtile mapping; and
5. fused WSE reductions and matrix traversal.

The public novelty search must be refreshed before submission. Unpublished and
proprietary overlap remains possible.

## Staged experiments

### 000: CPU oracle

- Independent dense FP64 KKT solve.
- Direct dual two-RHS cross-check.
- Fused two-RHS PCG reference.
- Mathematical invariances and failure behavior.
- Deterministic QEq-shaped trajectory.

Gate: all correctness and invariance tests pass before CSL work begins.

### 001: single-PE f32 dual solve

- Small dense SPD QEq-shaped matrices.
- Two right-hand sides stored side by side.
- Charge constraint and observables computed on device.
- Host FP64 KKT comparison.

Gate: establish the f32 numerical floor and local-memory budget without hiding
an f64 correction on the host.

### 002: rectangle reductions

- Reuse or adapt the SDK full-rectangle reduction topology with notices.
- Fuse the scalar products required by the two PCG recurrences.
- Separately measure synchronization, reduction, and local vector cycles.

Gate: demonstrate a meaningful simulated-cycle reduction versus independent
reductions while preserving numerical results.

### 003: matrix-free QEq operator

- Replace dense matrices with a chemistry-derived interaction representation.
- Keep geometry and neighbor metadata resident.
- Apply both right-hand sides during one coefficient traversal.
- Audit memory per atom and communication per neighbor.

Gate: a representative system must fit with useful local-memory headroom.

### 004: generated trajectory coherence

- Cold start.
- Previous-frame warm start.
- Linear extrapolation.
- Residual replacement and strict f32 correctness gates.

Gate: establish a controlled simulator measurement protocol and determine
whether predictor cost is visible in total on-PE cycles.

### 005: chemistry-derived trajectory replay

- Versioned, checksum-validated chemistry schema.
- Pinned LAMMPS/ReaxFF trajectory and source charges.
- Independent reconstruction and FP64 KKT agreement.
- Cold, previous-frame, and linear-extrapolation simulator arms.

Gate: achieve a material cycle reduction while maintaining source-charge,
rounded-oracle, fresh-residual, and charge-conservation checks. Treat one small
trajectory as feasibility evidence, not a chemistry-general claim.

### 006: exact CHO sparse multi-PE replay

- GPL-separated in-fix export of the official 105-atom CHO system.
- One atom and one sparse Hessian row per PE on a 15-by-7 rectangle.
- Fixed union topology with per-frame weights and two fused right-hand sides.
- Rectangle vector exchange and packed scalar reductions, followed by a
  streaming-exchange ablation.
- Fixed-traffic split-versus-batched transfer ablation for the two RHS
  directions.
- Resident four-frame source and WSE-native predictor comparisons.

Gate: first reproduce both frame-zero sparse products against an independent
host f32 oracle; then complete the 16-frame PCG replay with fresh-residual,
charge, KKT, energy, and dipole checks in two byte-identical simulator runs.

Status through 2026-07-20: frame-zero sparse products and the distributed PCG solve
have each passed two deterministic replications with independent host gates.
All 64 host trajectory/predictor solves have completed at a gate-safe profile,
and the full frames-0--15 linear device replay has passed twice with byte-
identical scientific records and 9,548,166 timestamped cycles.  The exact 2-D
allgather and matched frozen-M1 exchange control have also each passed twice;
the exact arm reduced source-counted payload word-hops by 90.988% but took 994
more simulator cycles.  An equal-payload Hamiltonian snake passed twice at
25,455 cycles, 3.696x the 2-D arm, showing a large schedule-shape effect while
still combining depth, granularity, task, and owner-mapping costs.  The exact
2-D route has now also replaced only `gather_p` in a matched one-update PCG
diagnostic.  Two paired replications were bitwise identical across 26,145 f32
and 1,260 u32 slots per arm.  They measured 46,632/5,935 control and
47,617/6,909 exact end-to-end/nested-gather cycles: a 985-cycle (2.112%)
end-to-end penalty while modeled update traffic fell from 512,376 to 291,876
word-hops (43.0348%).  Gate C then applied the substitution to all 43
`gather_p` calls in the complete frozen solve.  Two paired replications
preserved the compared scientific state and iteration traces bit for bit.  The
matched control/exact arms measured 1,196,301/1,237,495 cycles while modeled
communication fell from 13,343,702 to 3,862,202 word-hops: a 71.056% traffic
reduction with a 41,194-cycle (3.443%) penalty. Gate D then compared control,
split exact, and batched exact full solves in
three deterministic Latin-order blocks, nine simulator invocations total.
Every arm passed bitwise parity and chemistry validation. Batching reduced the
sum of 43 `gather_p` envelopes from 316,480 to 264,837 cycles (-51,643,
-16.317935%) and full-solve cycles from 1,258,006 to 1,204,084 (-53,922,
-4.286307%). It recovered 84.221599%/87.265136% of the split-control
gather/full-solve deficits but remained 9,675/7,869 cycles above the
255,162/1,196,215 control. Because both exact arms model exactly 3,862,202
word-hops, this is fixed-traffic DSD-transfer batching evidence. Gate E-A subsequently completed all six preregistered CHO105 rectangles and
all 54 retained arm invocations with fail-closed correctness/provenance gates.
Batched exact transfer improved over split exact transfer in every rectangle
but remained slower than the SDK control. Genuine system-size and
chemistry-family generalization, full device predictor controls, on-PE
predictor timing, and finer schedule attribution remain open. These are finite
SDK 2.10 Fabric Simulator results; they make no physical WSE-3, trajectory,
scaling, energy, wall-clock, or chemistry-general claim.

### 017: capacity-dependent route co-packing

- Restricted fixed-state mechanism (`S`), masked production intervention
  (`M`), and legacy candidate-augmentation control (`L`).
- Exact 3,360-cell denominator with no outcome-selected sentinels.
- Independent shard validation, fixed-state analytical lower-bound
  certificates, full-denominator aggregation, and preregistered replay views.
- Separate later gates for synthetic lowering, generated CSL, Fabric
  correctness/cycles, real chemistry, and physical WSE-3.

Current status through 2026-07-27: the 14-file causal phase source gate passes
154 focused tests and the bounded mint census is outcome-free. The retained
execution package and external GitHub anchor are absent, so no causal cell is
authorized. The exact runner environment is Windows/CPython 3.11.7 with a
pinned NumPy/SciPy/HiGHS closure; Ubuntu/EC2 is reserved for the later
CSL/Fabric lane unless a new Linux causal package is prospectively frozen.

### 007: hardware validation

- Full-wafer and sub-wafer scaling.
- Actual solve and MD-step time.
- Energy and power where available.
- Comparison with a trusted CPU/GPU ReaxFF or charge-aware MLIP implementation.

No hardware-performance conclusion is valid before this stage.

## Flagship chemistry targets

The first chemistry-derived sequences should span conditioning and motion:

- water or aqueous ions;
- ferric hydroxide or FeCl3 in water;
- an energetic molecular crystal such as RDX;
- an electrochemical or catalytic interface as the eventual flagship.

Parameter files and trajectory snapshots require explicit provenance and
redistribution checks.
