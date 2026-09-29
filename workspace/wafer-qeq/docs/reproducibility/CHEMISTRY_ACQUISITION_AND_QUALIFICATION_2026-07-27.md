# WaferQEq chemistry acquisition and qualification plan

Date: 2026-07-27  
Status: plan only; no chemistry payload acquisition is authorized  
Machine-readable record:
[`data/chemistry-acquisition-qualification-v1.json`](../../data/chemistry-acquisition-qualification-v1.json)
Owner and upstream request packet:
[`CHEMISTRY_LICENSE_PROVENANCE_REQUEST_2026-07-27.md`](CHEMISTRY_LICENSE_PROVENANCE_REQUEST_2026-07-27.md)

## Decision

WaferQEq does not yet have a redistribution-cleared real-chemistry cohort.
The existing CHO17 and CHO105 files are strong internal numerical fixtures,
but their own manifests say `local-only-pending-review`. The historical Gate-E
archive is also ineligible: it depends on restricted CHO105, contains
SDK-derived artifacts requiring EULA review, and predates this cohort's
groupwise split.

The best primary-source acquisition root is the signed, immutable
[LAMMPS stable 22Jul2025 update 4 release](https://github.com/lammps/lammps/releases/tag/stable_22Jul2025_update4),
resolved to commit
[`611ca3b7f8525ba802373b04f9e3d632d515f7e3`](https://github.com/lammps/lammps/commit/611ca3b7f8525ba802373b04f9e3d632d515f7e3).
Its repository [GPL-2.0 license](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/LICENSE)
is explicit and hashed in the manifest. That is not yet treated as item-level
clearance: the candidate force-field and structure files do not themselves
carry captured license bytes or SPDX headers.

OpenKIM supplies permanent identifiers, citations, and complete parameter
package metadata, but the official file lists for the four relevant packages
contain no license file. The current OpenKIM upload form says a distribution
license is required and recommends CDDL-1.0, but that general policy does not
establish the license of these older items. Therefore OpenKIM is citation-only
until an item-specific license is obtained:

- [CHO, `SM_584143153761_001`](https://openkim.org/id/Sim_LAMMPS_ReaxFF_ChenowethVanDuinGoddard_2008_CHO__SM_584143153761_001)
- [ZnOH, `SM_449472104549_001`](https://openkim.org/id/Sim_LAMMPS_ReaxFF_RaymandVanDuinBaudin_2008_ZnOH__SM_449472104549_001)
- [FeHO, `SM_222964216001_001`](https://openkim.org/id/Sim_LAMMPS_ReaxFF_AryanpourVanDuinKubicki_2010_FeHO__SM_222964216001_001)
- [RDX/CHNO, `SM_107643900657_001`](https://openkim.org/id/Sim_LAMMPS_ReaxFF_StrachanVanDuinChakraborty_2003_CHNO__SM_107643900657_001)
- [OpenKIM model-upload license requirement](https://openkim.org/kim-model-upload-prep.pdf)

The four inspected OpenKIM metadata records also have an empty DataCite
`rightsList`. Their KIM specification records contain the impossible date
`29-Feb-2019`, while the corresponding simulator-model specification records
say `28 Feb 2019`. These are provenance discrepancies to resolve with
OpenKIM, not fields WaferQEq may silently normalize.

No parameter, structure, archive, or trajectory was downloaded while preparing
this plan.

## Current repository inventory

| Asset | What it is | Current status | New cohort |
| --- | --- | --- | --- |
| CHO17 `arrays.npz` | 17-atom, 16-frame generated dense QEq payload | SHA-256 `13b8885ad78ebbfe7044285bd66bf162807bde44fbb8b446c77f1d55e75cd0e8`; local-only pending review | Ineligible |
| CHO17 raw trajectory | locally generated coordinates and source charges | SHA-256 `de6a8d05e276f8d3a8f13615a6c8cd48093e9345f67a1c62a0663cce9f519e3d`; local-only | Ineligible |
| CHO105 exact payload | 105 atoms, 16 frames, exact exporter evidence | arrays `1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83`; source evidence `9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74` | Historical golden differential only |
| CHO105 prehardening/replay | byte-identical arrays and source evidence with older manifests | duplicates, not independent observations | Ineligible |
| Gate-E campaign v4 | prior CHO105 Fabric Simulator evidence archive | SHA-256 `d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f`; SDK EULA review pending | Ineligible |
| Synthetic QEq/system generators | generated numerical fixtures and synthetic demand graphs | useful for engineering and theorem tests | Not chemistry evidence |

`THIRD_PARTY.json` remains authoritative: the project license is unselected;
the LAMMPS exporter boundary and the independent reconstruction's authorship
boundary are release-blocking. The current data policy correctly ignores
`data/raw`, `data/generated`, and NPZ payloads.

## Source-qualified candidate roots

There is no universal README assumption. Each system must carry its own
applicability/warning receipt: authoritative source kind, path and URL;
captured receipt bytes and SHA-256; the chemistry scope reviewed; and the
review decision. CHO, ZnOH, RDX, FeOH, and HNS currently point to their
upstream README context. The water candidate may use the frozen
`in.water.qeq` input as its authoritative source context rather than inventing
a README requirement. All receipt bytes, hashes, scopes, and decisions remain
null or unresolved in this plan, so all six candidate systems and the
aggregate cohort remain ineligible.

| Role | System | Force-field parameters | Atomic structure | QEq/input | Status |
| --- | --- | --- | --- | --- | --- |
| Primary | CHO hydrocarbon oxidation | [`ffield.reax.cho`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/CHO/ffield.reax.cho) | [`data.CHO`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/CHO/data.CHO) | [`param.qeq`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/CHO/param.qeq), [`in.CHO`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/CHO/in.CHO) | Not acquired; item license unresolved |
| Qualification | bulk water | [`qeq_ff.water`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/water/qeq_ff.water) | [`data.water`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/water/data.water) | [`in.water.qeq`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/water/in.water.qeq) | Stable sentinel, not oxide primary |
| Primary | Zn/O/H aqueous-oxide | [`ffield.reax.ZnOH`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/ZnOH2/ffield.reax.ZnOH) | [`data.ZnOH2`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/ZnOH2/data.ZnOH2) | [`param.qeq`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/ZnOH2/param.qeq), [`in.ZnOH2`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/ZnOH2/in.ZnOH2) | Not acquired; chemistry review required |
| Primary | RDX energetic material | [`ffield.reax.rdx`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/RDX/ffield.reax.rdx) | [`data.RDX`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/RDX/data.RDX) | [`param.qeq`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/RDX/param.qeq), [`in.RDX`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/RDX/in.RDX) | Not acquired; energetic condition review required |
| Alternate | Fe/O/H aqueous-oxide | [`ffield.reax.Fe_O_C_H`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/FeOH3/ffield.reax.Fe_O_C_H) | [`data.FeOH3`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/FeOH3/data.FeOH3) | [`param.qeq`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/FeOH3/param.qeq) | Use only if ZnOH fails a frozen gate |
| Alternate | crystalline HNS | [`ffield.reax.hns`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/HNS/ffield.reax.hns) | [`data.hns-equil`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/HNS/data.hns-equil) | [`in.reaxff.hns`](https://github.com/lammps/lammps/blob/611ca3b7f8525ba802373b04f9e3d632d515f7e3/examples/reaxff/HNS/in.reaxff.hns) | Ineligible pending citation/provenance clarification |

The HNS README assigns pages 962–969 and report `SAND2014-15518J` to HNS,
whereas the Sandia/OSTI records identify HNS on page 878 under
`SAND2014-15638PE`; page 962 is associated with PETN. HNS therefore remains
ineligible until the upstream source or authors clarify the citation and
parameter applicability.

The manifest freezes the exact required path set for every candidate (25
assets total). Missing and extra paths both fail. Every asset has a separate
item-level `license_receipt` whose receipt bytes, SHA-256, scope, and decision
are null/unresolved until acquisition and legal review. This is distinct from
the expected payload byte count and frozen Git blob identity. Eligibility is
derived fail closed: a hand-edited `true` cannot override an unacquired asset,
unresolved receipt, missing applicability receipt, or chemistry gate.

These asset classes are separate:

1. A force-field file is a parameterization, not a structure.
2. A `data.*` file is an initial atomic configuration, not a trajectory.
3. A trajectory is generated by a versioned engine, condition, and random
   stream; it is not an upstream structure.
4. A periodic supercell is a deterministic derived structure and needs its own
   transform receipt and redistribution decision.
5. A QEq operator export is derived numerical evidence and needs exporter and
   source-engine custody.

## Reference and qualification ladder

The source engine is stock LAMMPS `stable_22Jul2025_update4`, built with the
REAXFF package. The exact executable, compiler, CMake cache, linked libraries,
and source tree must be hashed. Run a one-rank FP64 reference and a four-rank
differential. The stable documentation establishes that `fix qeq/reaxff` can
take parameters from the ReaxFF file or an explicit `itype chi eta gamma` file,
uses hard-coded Å/eV/e units, and requires neutral group charge:

- [`fix qeq/reaxff`](https://docs.lammps.org/stable/fix_qeq_reaxff.html)
- [`pair_style reaxff`](https://docs.lammps.org/stable/pair_reaxff.html)
- [`replicate`](https://docs.lammps.org/stable/replicate.html)

The custom exporter must be ported to the frozen commit. Each retained frame
must round-trip the exact atom IDs, periodic images, sparse operator action,
both right-hand sides, warm starts, source charges, and solver status. Stock
LAMMPS is a software differential; the independent FP64 KKT solve remains the
numerical reference.

Qualification fails closed on a changed source blob, missing license bytes,
unsupported element/type map, periodic dimension not greater than the QEq
upper cutoff, nonfinite value, atom-ID duplication, operator-action mismatch,
or source nonconvergence.

## Realistic minimum cohort

The minimum inferential cohort is CHO + ZnOH + RDX:

- three frozen chemistry roots and two system-size cells per root (six cells);
- five trajectory-seed groups nested within each cell;
- 30 whole-trajectory primary conditional units total, not 30 independent
  chemistry samples;
- 64 consecutive host-validated frames per group (1,920 frames);
- one preselected contiguous 16-frame device window per group (480 Fabric
  Simulator frames).

The upstream CHO, ZnOH, and RDX examples are 105-atom, approximately
25-Angstrom smoke/format configurations. Their box, density, example input,
and run length are not scientific production conditions. S0 must instead be
produced by a sealed, chemistry-reviewed densification and equilibration
protocol and pass the periodic-cutoff and all condition gates. S1 is a deterministic
2×2×2 replication of qualified S0. Every transform records replication
factors, cell matrix, atom-ID map, pair ID, exact atom and element counts,
command, tool version, and output SHA-256. S1 is paired with S0 by chemistry
root and seed index; it is not an independent chemistry root. Cropping,
molecule splitting, and any unreviewed ad hoc packing or densification
procedure fail closed.

Seed indices 0–1 are development, 2 is validation, and 3–4 are blind. The seed
is derived with SHA-256 domain separation over cohort, system, size, and seed
index. All frames and continuations from one group remain together. The
64-frame window is consecutive at a frozen stride; the 16-frame device window
is a contiguous subwindow selected by a predeclared hash-derived offset.
Failures are retained.

The whole trajectory group is the primary conditional unit. Aggregate frames,
start variants, schedule-null chains, and source replays within group first;
then compare paired S0/S1 summaries within root and seed-index pair, summarize
the six cells within their three roots, and finally report the finite cohort.
The 1,920 host frames are not an inferential `n=1920`; the 480 device frames
are preselected subsets of those host frames, not 480 additional observations.
Neither deterministic S1 replication nor repeated mappings/controls inflates
`n`. Generalization stops at the finite CHO/ZnOH/RDX roots: this design does not
license population claims about other reactive, aqueous, or energetic systems.

All scientific conditions remain unresolved. Before validation generation or
any aqueous, oxide, oxidation, or energetic-material claim, a chemistry
reviewer must freeze acceptance criteria and pass all seven gates:
The evaluation unit is candidate system x declared production size cell (six
root-size units in the minimum inferential cohort). Every applicable unit must
pass separately; a pass cannot be pooled across roots or sizes or inferred
from the unresolved global gate template.


1. a molecule/species-aware densification protocol;
2. the ensemble, temperature, pressure/state point, and equilibration policy;
3. stationarity diagnostics over predeclared windows;
4. density bounds appropriate to the declared regime;
5. pressure bounds and fluctuation summaries appropriate to the ensemble;
6. species and bond-state plausibility within the parameter training scope;
7. a correlation-time estimator and frame stride/cadence decision.

The machine record requires one canonical evidence ledger covering the exact
Cartesian product of six named root-size IDs and seven gate IDs: 42 unique
rows, with no missing, duplicate, or extra key. Each row binds its acceptance
criteria hash, individual state/decision, review-receipt hash, and evidence
hash. The canonical sorted ledger receives its own SHA-256. In this plan the
ledger is uncreated, its hash is null, and the gate templates/receipt hashes
remain unresolved. A single global decision cannot substitute for these 42
rows. Any unresolved or failed row remains visible and fails closed; the
upstream example run cannot substitute for any gate.

## End-to-end correctness

Every frame must report, with thresholds frozen after development and before
validation:

- signed and absolute total-charge residual;
- independently recomputed residuals for both S and T systems;
- KKT stationarity, feasibility, and scaled backward error;
- maximum, RMS, and element-stratified charge error versus FP64 KKT, with the
  LAMMPS source difference reported separately;
- QEq energy error for `chi^T q + 0.5 q^T H q`;
- run-0 ReaxFF energy-component and force replay after reinserting candidate
  charges; and
- frozen charge moments/structure factors plus chemistry-reviewed RDF,
  thermodynamic, species, or bond-order observables.

A source or WSE nonconvergence remains in the dataset. It cannot be removed
silently or turned into a performance-only frame.

## Frozen solver-start controls

Freeze the mode set, formulas, adapter, reset/fallback rules, and accounting
after development and before validation. The three candidate controls are:

1. **Cold neutral:** all-zero `q0` for the declared neutral group.
2. **Previous candidate frame:** use only the immediately preceding candidate
   result in the same group, role, and evaluated order. An invalid or
   nonconverged predecessor causes a counted cold fallback; never scan backward
   or use a LAMMPS source result.
3. **Projected extrapolated candidate:** when the two immediately preceding
   candidate results are valid, form `qhat = 2*q[t-1] - q[t-2]` and project
   onto `sum(q)=Q`. Missing/invalid history causes a counted cold fallback;
   never skip frames.

The **source-LAMMPS start** is a fourth, diagnostic-only mode for solver-basin
and implementation diagnosis. It is excluded from primary correctness and
performance comparisons, may not feed candidate history, and cannot be
reported as a production warm start. Charge-space controls use one sealed
deterministic adapter to the algorithm's complete iterative state; dual-RHS
implementations derive, record, and reset both `s0` and `t0` histories.

Reset all charge and auxiliary history at every trajectory-group boundary and
every development/validation/blind role boundary. Missing history falls back
to cold neutral. Count predictor invocations, projection work, fallbacks and
rejections, and report both predictor-only cost and end-to-end cost including
the predictor. A temporal permutation discards original-order starts and
recomputes history in its sealed order, so it cannot preserve per-frame
numerical endpoints by construction.

## Matched graph and mapping nulls

- **Random PE permutation:** preserves the algebraic operator and RHSs, solver
  algorithm/configuration, numerical precision/data representation, PE
  rectangle/resources, and frame order. It does **not** preserve ordinary
  floating-point arithmetic: mapping can change reduction order, rounding,
  convergence decisions, and endpoints. Before validation, seal either (a)
  canonical, mapping-independent reproducible reductions for every global dot
  product/norm/convergence reduction, or (b) an identical fixed iteration
  count with early stopping disabled. In both modes report mapping-to-mapping
  maximum/RMS charge divergence, residual/KKT and QEq-energy divergence, plus
  iterations, stopping reason, convergence status, and bitwise equality.
- **Dihedral/orientation null:** identical graph/operator under
  rotation/reflection and reciprocal rectangle orientation.
- **Degree/payload/hop-matched endpoint swap:** operate only on a simple
  directed graph and preserve exact in/out degree, payload bins, hop bins, and
  edge count. For two distinct edges `u->v` and `x->y`, propose `u->y` and
  `x->v`; reject a shared-endpoint/degenerate selection, self-loop, duplicate
  proposal, edge already present outside the removed pair, unchanged edge set,
  or payload/hop-bin mismatch. Target ten accepted swaps per original edge.
  Each chain gets the bounded proposal budget
  `min(1_000_000, max(10_000, 100*target))`; exhaustion fails the chain closed
  without relaxing rules or accepting a partial target. Run all five
  independently SHA-256-derived, presealed chains and retain every outcome--no
  outcome-based chain selection. Per chain report attempts, accepted swaps and
  rejection counts; retained-edge overlap count/fraction and directed-edge
  Jaccard similarity; reachable ordered-pair count/fraction; weak/strong
  component counts and size summaries; and every simple/degree/bin/edge-count
  invariant before and after. This remains schedule-only and never a
  chemically valid operator.
- **Temporal-order permutation:** preserves only the multiset of frame IDs,
  coordinates, algebraic operators, RHS payloads, and marginal graphs. Reset
  at group/role boundaries, discard original-order `q/s/t` starts, and
  recompute candidate history sequentially in the sealed permuted order. It
  therefore cannot claim per-frame numerical endpoint preservation. Join by
  original frame ID and report charge/residual/KKT/energy/iteration/stopping
  divergence plus predictor, projection, and fallback counts.

## Schedule attribution controls

- **Local-only/no-communication:** execute the sealed local kernel/instruction
  workload and synchronization skeleton with all inter-PE messages suppressed.
  Report local kernel calls/cycles, idle/synchronization cycles, and confirm
  zero messages.
- **Communication-only:** replay sealed destinations, payload sizes, phases,
  and synchronization while replacing numerical chemistry kernels with a
  deterministic no-op or payload-integrity stub. Report messages/bytes,
  communication/blocking/synchronization cycles, and stub failures.

Both controls are schedule-attribution controls only. Neither represents the
QEq operator, produces valid charges, supports numerical-correctness claims,
or supplies any chemistry evidence.

## Immediate next actions

1. Send the scoped questions in
   [`CHEMISTRY_LICENSE_PROVENANCE_REQUEST_2026-07-27.md`](CHEMISTRY_LICENSE_PROVENANCE_REQUEST_2026-07-27.md),
   select the project license, and decide whether repository-level GPL is
   sufficient for these specific parameter and structure items. Retain and
   hash direct written confirmation or item-level license bytes.
2. Port the exporter to commit
   `611ca3b7f8525ba802373b04f9e3d632d515f7e3` and bind a clean source seal.
3. Obtain chemistry review of CHO, ZnOH, and RDX applicability and freeze one
   condition per regime.
4. Only after a separate owner approval, run a whitelist-only acquisition into
   an ignored private cache. Verify tag, commit, expected bytes, Git blob IDs,
   item-level license, and SHA-256 before opening any payload.
5. Run stock-LAMMPS smoke, one-/four-rank differential, exact export
   round-trip, S0/S1 structural checks, and only then generate development
   trajectories.

Until actions 1–3 close, real-chemistry acquisition is a hard blocker, not a
background housekeeping task.
