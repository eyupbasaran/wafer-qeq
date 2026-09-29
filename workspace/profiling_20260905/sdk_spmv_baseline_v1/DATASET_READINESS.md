# Larger-chemistry dataset readiness

Reviewed locally on 2026-09-06. This is a readiness assessment and proposed approval path, not acquisition, chemistry generation, qualification of a new system, or permission to execute. No VM, compiler, MD engine or new chemical solve was invoked. Existing sources, registries and payloads remain unchanged.

## Present evidence

The inspection covered the four manifests under `wafer-qeq/data/generated`, their declared payload SHA-256 values, the actual payload file hashes, the acquisition registry, and the qualified multirow layout/driver constraints. Hash matching establishes file custody; it does not newly validate chemistry.

| Payload | Atoms / frames | Intended use and limit |
|---|---:|---|
| `lammps-reaxff-cho105-exact-v1` | 105 / 16 consecutive | Existing exact-export development trajectory; current device comparison uses frame zero. |
| CHO105 `-prehardening` and `-replay` copies | 105 / 16 each | Same payload hash as CHO105; no additional system or trajectory evidence. |
| `lammps-reaxff-cho-pentane-17-v1` | 17 / 16 consecutive | Smaller analytical-reconstruction correctness fixture using the same CHO force field; no scale or independent chemical-family evidence. |

All four actual payload hashes match their manifests. The two distinct hashes are CHO105 `1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83` and CHO17 `13b8885ad78ebbfe7044285bd66bf162807bde44fbb8b446c77f1d55e75cd0e8`. All four manifests say `local-only-pending-review` for redistribution. Sixteen adjacent frames must not be counted as sixteen independent systems.

The registry dated 2026-07-27 remains `plan-only-no-payload-acquisition-authorized`: acquisition is disabled, all six candidate systems are ineligible, and all 25 candidate asset entries have null `acquired_sha256`. This is the state of that registry, not a claim that every unrelated workspace directory was exhaustively searched. Its candidate CHO assets at the newer frozen engine revision are distinct from the existing older development fixture.

## Shortest defensible first pilot

**Proposed route:** one chemistry-reviewed larger C/H/O configuration, using the existing CHO model family and exact-export format. This minimizes changes in element types, parameter interpretation and reference plumbing. It is a planning preference, not a finding that the CHO smoke state is physically adequate or that a larger case already exists.

1. Obtain one separately scoped development-pilot decision covering the exact assets, private cache, engine/exporter, size, conditions, generation commands and compute budget. Preserve the existing registry and its blocked cohort status. The decision must explicitly resolve which outstanding obligations below apply; this document waives none.
2. Have a chemistry reviewer select a physically meaningful density/cell and state point within the force-field scope. The registry classifies the approximately 25-angstrom upstream examples as smoke configurations, not production states. Simply replicating that state does not establish physical suitability.
3. After permission and source qualification, construct or obtain one genuinely larger atomic configuration and recompute all neighbor-image interactions and the QEq operator. A periodic supercell can test scale if its physical conditions and cross-boundary interactions are valid. It is still a derived system, not an independent chemistry family. A block-diagonal copy of H is only a synthetic test.
4. Qualify one snapshot before generating a trajectory or launching device work. Record exact source hashes, atom/cell mapping, operator/RHS/source-charge data and independent numerical checks. Select the pilot size from actual storage and simulator-budget estimates, not an arbitrary target atom count.
5. Expand only after this pilot passes: additional larger size, then an independently prepared trajectory/condition. Keep development and validation provenance separate. Existing CHO105 frames can extend regression coverage in parallel after frame-aware driver qualification; they cannot substitute for scale.

The existing inferential-cohort protocol requires 42 condition-ledger rows: six root-size units times seven gates. One reviewed pilot cannot unlock that cohort. A new limited pilot must have its own approved scope; it must not relabel the old cohort as eligible or silently replace its criteria.

## Missing decisions and qualification work

| Obligation | Recorded gap | Required first-pilot evidence |
|---|---|---|
| Asset permission and custody | No candidate item-level license receipt, acquired hash or approved acquisition command/whitelist | Exact required asset set and hashes; captured permission/license scope and affirmative owner decision. The CHO set is `ffield.reax.cho`, `param.qeq`, `data.CHO`, `in.CHO`, `lmp_control`. Local reuse does not imply release clearance. |
| Project/source release policy | Project license, GPL compatibility/source-offer policy, exporter source boundary and reconstruction authorship unresolved | Explicit decisions for the proposed private use and eventual release. These are recorded policy prerequisites, not a new legal conclusion. Keep redistribution blocked until resolved. |
| Model applicability | CHO warning/applicability receipt has null bytes, hash and scope, with no chemistry approval | Captured, hashed warning/applicability material plus a reviewer decision for the exact parameterization, composition and conditions. |
| Production conditions | Seven gates have no frozen criteria or passing evidence | Per pilot: reviewed densification; ensemble/state point; stationarity; density; pressure; species/bond state; correlation-time/frame-stride policy. A static snapshot makes no trajectory-stability claim; any narrower diagnostic scope requires an explicit decision. |
| Frozen stock reference | `stable_22Jul2025_update4`, commit `611ca3b7f8525ba802373b04f9e3d632d515f7e3`, is recorded as not built | Pinned REAXFF build; one-rank FP64 and four-rank differential checks; extracted and explicit QEq parameters where supplied. Existing CHO105 used older commit `c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf`. |
| Exact exporter | Port to the frozen stock commit and source custody unresolved | Exact neighbor-image/operator, source-charge and iteration export; round-trip operator-action replay; preserve periodic image multiplicity and QEq sign conventions. |
| Independent reference | FP64 KKT implementation exists, new clean source seal pending | Sealed reference; direct constrained solve when feasible, otherwise strict iterative reference with independently recomputed residual/KKT. Freeze residual, neutrality, charge and energy criteria before performance selection; do not relax current accepted chemistry limits after results. |
| Generation record | No new larger payload | Source hashes, cell transform, replication vector if any, atom-ID map, command/tool versions; engine/build hashes, seeds, conditions, neighbor policy, equilibration, frame cadence, logs and payload hashes for trajectories. |

## Device and resource prerequisites

- The qualified control is compile-time restricted to `N=105`, `MAX_DEGREE=66`, and R1/15-by-7 or R3/7-by-5. Larger N is not a parameter-only run; host packing, indices, ABI, ownership, numerical reference, memory and compiled code need a separate qualification.
- `global_vector[2*N]` alone occupies **8N bytes per PE**. Add ELL values/indices, state, traces, code, stack requirements and SDK communication buffers. Sparse halo storage or the official distributed representation should be evaluated before choosing a larger full-replication design. Do not infer a usable maximum N from 48 KiB divided by eight.
- Before any future compile/runtime, estimate actual N, nonzeros, maximum row length, block/halo sizes, dtype/index ranges, padding, per-PE balance, service/route resources and total PE shape. Report both stored union slots and current-frame mathematical nonzeros. Subsequent complete ELF fit checks must cover all PEs; allocated-section fit alone is not a stack bound.
- Bound simulator work, wall-clock timeout, disk/evidence growth and capture count in a separately reviewed execution plan. No remote command, acquisition or chemistry execution follows from this readiness note. Hardware throughput, power and energy remain outside the simulator evidence.
- First-pilot acceptance requires a correct operator, valid numerical/chemistry scope, data custody and feasible representation. A large atom count or successful SpMV transfer alone does not satisfy these gates. Retain every failed case and the reason; do not select only favorable matrices.

## Sources and remaining uncertainty

- [Acquisition and qualification registry](../../wafer-qeq/data/chemistry-acquisition-qualification-v1.json): `policy`, `candidate_systems`, `condition_qualification`, `reference_engines`, `generated_artifact_rules`, `open_blockers`.
- [CHO105 manifest](../../wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1/manifest.json) and [CHO17 manifest](../../wafer-qeq/data/generated/lammps-reaxff-cho-pentane-17-v1/manifest.json): source identities, frame counts, payload hashes and release status.
- [Qualified layout](../multirow_v1/device_v1/layout_multirow_control.csl), lines 36-43, and [PE source](../multirow_v1/device_v1/pe_multirow_control.csl), lines 59-85: frozen shapes, ELL storage and replicated vector.

The available records do not establish a newly approved acquisition, chemistry reviewer, production state point, usable larger snapshot or updated exporter qualification. Obtaining those decisions is the next readiness deliverable. No runtime performance or chemistry calculation was performed for this assessment.
