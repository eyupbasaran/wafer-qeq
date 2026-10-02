# CONP/ME local feasibility: a post-treatment consistency lead

**Decision: LEAD ONLY.** The bounded investigation found a concrete external
code path and an independently reconciled numerical effect. It does not yet
justify a paper, a production-bug claim, an exact-filter performance project,
or a new MD campaign. The original represented-FP32 E1 gate remains unpassed.

The numerical work completed at 2026-10-01 23:17:18 UTC, before the separate
01:05:14 UTC cap. No native compiler, solver, MPI, MD, VM, simulator or hardware
run occurred. The broader research goal is not marked complete.

## Source and actual consumer

We inspected CONP/ME commit `551b0a9c96a9fbd529795da3b2c82b4c7cbe103a`, dated
15 May 2022. The repository's `master` ref was still that commit at inspection;
this is a separate older plugin, **not the current LAMMPS ELECTRODE package**.
Twelve pinned source, documentation, test and example files are preserved with
Git-blob and SHA-256 identities in `SOURCES.json`; the upstream GPL-2.0 license
and original source notices are retained. Downloaded input scripts and tests
were read as data, never executed.

The README documents a global electroneutrality option, on by default. For
potential-controlled cells without the S-matrix option, it enables a
post-treatment step. In `fix_conp_ME.cpp`:

| Source lines | Observed operation | Consequence for this review |
|---|---|---|
| 1020–1038 | Enable post-treatment for neutrality-on potential control | A real optional application path, not our own acceptance harness |
| 1745–1754, 7382–7406, 7141–7155 | Sum electrolyte charges, separately accumulate electrode charges, then reduce/add rounded totals; iterative paths instead supply stored total plus accumulated increments | The branch argument is not an exact fresh sum of final atom charges |
| 7271–7278 | Early return when `fabs(qsum_totalGA) < 5e-14` | Strict binary64 absolute threshold; equality takes correction |
| 7283–7318 | Change electrode charges, B0/potential-related state, Uchem and electrode statistics | Branch has real downstream writes, but their physical significance is unmeasured |
| 7109–7122 | `reset_nonzero()` adds binary64 epsilon to **every** electrode charge without testing whether it is zero | A later mutation can invalidate an earlier neutrality observation |
| 6592–6601, 7089–7099, 7403–7414 | PCG, CG and inverse paths call that mutation after post-treatment, then refresh/communicate state | Merely improving the earlier sum/comparison cannot prevent the later bias |

The PPCG path at 6006–6019 does not contain this reset call in its reviewed
tail. The observation is not generalized to every solver or package. The
helper `electro_control_GA.cpp:799–813` uses local/OpenMP and MPI double sums
for `calc_qsum`; the investigation did not execute a particular reduction tree.

## Local results and their exact scope

Both upstream example data files below 500,000 bytes were selected from the
pinned tree **before** numerical diagnostics. Their input scripts supply
charge assignments. The 2nm script has neutrality on and a 3-by-3 replication;
the small nanochannel script has neutrality off. Both outcomes are preserved.
All variants are input charges, not solved endpoint or trajectory snapshots.

### Summation can cross the branch threshold on supplied input charges

For the 1,934-atom `2nm_GRA` stored input, the exact sum of represented binary64
charges is zero. The local file-order serial sum is
`-8.781864124784988e-14`, which would trigger correction if passed directly to
the branch. A balanced pairwise sum is `-8.881784197001252e-16`, which would
skip correction. `math.fsum` returns zero here. These are arithmetic diagnostics,
**not observed decisions from an executing CONP solver**; its actual grouped
and iterative inputs differ as described above.

The protocol retains four orders, pairwise/serial diagnostics and five
simulated partition counts. Their 49 checks per vector overlap, including
duplicate one-rank cases; they are not independent trials and mismatch counts
must not be reported as failure probabilities. File-order serial and exact
totals were separately reconciled. All simulated tree cases were not separately
recomputed by the independent verifier.

### The later scalar mutation breaks exact neutrality on these inputs

Replaying only `q[i] += 2^-52` on electrode entries gives:

| Input variant | Electrode count | Exact total before | Exact total after | Relative to `5e-14` |
|---|---:|---:|---:|---:|
| 2nm stored / script-assigned input | 616 | 0 | `1.3677947663381929e-13` | 2.7356 times |
| 2nm derived nine-copy input | 5,544 | 0 | `1.2310152897043736e-12` | 24.6203 times |
| Small nanochannel stored / script-assigned input | 480 | 0 | `1.0658141036401503e-13` | 2.1316 times |

For these particular magnitudes, every addition changes the charge by exactly
`2^-52`, so the total change is exactly `N_electrode * 2^-52`. This equality is
not claimed for all finite binary64 charges. The 2nm stored and assigned arrays
are duplicate numerical evidence, not independent examples. The nine-copy
variant is derived from the input script's replication factor; no positions,
matrix or MD were replicated/executed. The nanochannel script disables the
neutrality constraint and therefore is not a demonstrated violated enabled
constraint in that application run. The 2nm input has no zero electrode charges,
yet all 616 are changed by the reviewed scalar operation.

`probe.py` produced `RESULTS.json` with SHA-256
`c6ae05620b5bfaa15300c05403441131340b0d6d23acd0c25939010cf94d930f`.
It uses raw-word integer decoding at scale `2^-1074`, not the old FP32 candidate,
and checks strict threshold neighbors, zero, non-finite refusal and cancellation.
Eight synthetic cases are explicitly separate from upstream input data.
`verify_probe.py` uses an independent input parser and `Fraction.from_float`
arithmetic. `VERIFICATION.json` reconciles all five input variants' exact totals,
epsilon deltas and file-order serial results. This is same-host independent
arithmetic, not external replication or a compiled implementation test.

## What survives the strongest objections

There is a defensible **local software-consistency lead**: a neutrality-related
decision is followed by an unconditional charge mutation. A complete numerical
contract should specify whether neutrality applies before or after all such
mutations, and whether it is a tolerance or exact represented-input property.

However, the absolute changes are tiny. We have not measured correction weights,
capacitance, potential/force/energy changes, observable drift, iteration cost or
runtime. We did not find a reviewed source requiring exact binary64 classification
at this particular threshold. Ordinary accurate summation already resolves
the selected input examples; a complicated exact filter has no demonstrated
advantage and would not fix the later mutation. The upstream paper already
proposes a two-step neutrality post-treatment, so that broad idea is not new.

**Current best classification:** a source-grounded candidate for a small
regression/invariant report. Publication-quality numerical software research
requires a generalizable consequence and a convincing comparison with simple
repairs, not merely one old plugin's small bias. Current LAMMPS must not be
implicated by this evidence.

## The next decision, not an admitted run

Before any long experiment, the cheapest meaningful check would be an isolated
compiled reproduction of the exact post-treatment/reset/consumer sequence,
with a stated final-state contract and boundary/ordinary controls. It must
establish whether the effect survives the real path. Then a saved solved
state with correction weights and a physical error budget could distinguish
material consequences from harmless roundoff. A full MD campaign is premature.

Neither native compilation nor new MD/VM work is authorized by this feasibility
approval. No follow-on is launched automatically. If the consequence is merely
an innocuous tiny deviation, close this as an engineering observation and stop
the exact-filter application claim. If the real path and a meaningful physical
or cost consequence are demonstrated, define a new bounded protocol with
simple compensated/pairwise controls, final-state checks and genuine held-out
inputs. Do not retrofit the old FP32 results into that new claim.

## Primary references and reading limits

- Pinned plugin and source:
  https://github.com/kylincaster/LAMMPS_conp-ME/tree/551b0a9c96a9fbd529795da3b2c82b4c7cbe103a
- Associated paper abstract, not a full-paper novelty audit:
  https://arxiv.org/abs/2111.06704
- Current separate LAMMPS ELECTRODE documentation, not an implementation audit:
  https://docs.lammps.org/latest/fix_electrode.html

Readiness: share with these scope limits; not submission-ready. No publication,
general speedup, physical failure or implementation repair is claimed.
