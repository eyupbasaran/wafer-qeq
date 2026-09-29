# Independent review: first three zero-fill captures

Reviewed 2026-09-05. Scope: the retrieved `evidence-v1` captures
`0-baseline`, `1-vector210`, and `2-allbuffers`, the frozen `package-v1`,
candidate patches, and `analyze_zero_fill.py`. No VM access, compilation,
simulation, or evidence modification was performed for this review.

## Assessment: share with caveats

The first measured captures support a real **34.655492% reduction in
full-solver simulator cycles** for `allbuffers` against this campaign's
baseline, with unchanged captured scientific state. This is an implementation
optimization of local buffer initialization. These data do not establish a
new solver or communication algorithm, publication-level novelty, physical
hardware performance, or performance on larger systems.

| Uninstrumented control variant | Full-solver cycles | Reduction vs baseline |
| --- | ---: | ---: |
| Baseline scalar clears | 1,196,301 | Reference |
| `vector210`: two vector-clear sites | 870,085 | 27.268723% |
| `allbuffers`: vector clears plus `collective[16]` | 781,717 | 34.655492% |

The overall reduction is `(1,196,301 - 781,717) / 1,196,301`.
The corresponding speedup ratio is **1.5303505x**. The additional change
from `vector210` to `allbuffers` saves 88,368 cycles, or 10.156249% of
`vector210`. The name `allbuffers` refers only to these three clear sites;
other diagnostic and initialization buffers remain unchanged.

## Checks completed

- Recomputed SHA-256 for each raw capture and checked its validated result,
  package identity, frozen inputs, compile parameters, and arm-specific build.
  Package manifest SHA-256:
  `60e46123e5763670f0340f0fedc6a4b5284c3292198407eb326b0395d449e4a3`.
- Reconstructed each original pre-load compiled-tree hash by excluding only
  the three exact, reviewed runtime-generated ELFs. The full post-load tree
  matches its first capture. This independently rechecks
  `reconciliation-v1/materialization_reconciliation.json`.
- Loaded the byte-verified packaged host validator with Python bytecode
  writes disabled and reran `validate_single_capture("control", ...)` for
  all three captures. Status, chemistry, iteration traces, and timestamp
  gates pass. These are the existing scientific gates; this review does
  not claim a separately developed chemistry oracle.
- Compared dtype, shape, and raw bytes for every non-timing field:
  `x`, `residual`, `z`, `p`, `ap`, `fresh_residual`, `q`, `diagnostics`,
  `metrics`, `stats`, `status_words`, `path_audit`, `p_trace`, `ap_trace`,
  and `active_trace`. All **15 fields are bitwise identical** across
  the three arms; floating-point values are finite.
- All PEs retain stats `[43,41,43,0,0,0,6,7]` and control path audit
  `[0,43,43,0,0]`. Charge and solution differences against the ordered
  host execution are zero. Independent fresh-residual and chemistry gates
  also pass; scientific tolerances were not relaxed.
- Independently decoded 48-bit timestamps with scalar integer arithmetic,
  applied the frozen `20 - x - y` reference correction, and computed
  `max(end) - min(start)`. The three totals match both the capture results
  and the new analyzer. This measures the full solver's existing timed
  interval, not simulator wall-clock duration.
- Reviewed the analyzer's package binding, non-timing parity, timing bounds,
  unused-record checks, repeat alignment, and reduction denominator. Its
  nine synthetic self-checks pass. The complete six-capture `analyze()`
  pass was **not** run because repeat evidence is outside this snapshot.

## Baseline obligations and limits

The exact candidate patches add synchronous memory-DSD `@fmovs` fills and
replace only the two `global_vector[210]` clear loops, plus the
`zero_collective()` loop in the second ablation. Arithmetic, ownership
insertion, checks, traces, collective calls, and their source order remain
unchanged. The compiler can also change instruction layout and scheduling,
so the total cycle saving should not be presented as an independently
measured instruction-by-instruction clearing cost.

These clear sites are shared by the old communication paths:

- `gather_p()` clears the vector before the mode branch at original PE
  lines 623-647. Both the SDK AllReduce control and exact exchange use it.
- `gather_x()` at lines 323-330 and `zero_collective()` at lines 273-277
  are common solver operations.
- `solve_control()` and `solve_exact()` at lines 1569-1580 select the
  gather mode and call the same `start_solve()` implementation.
- The frozen capture driver explicitly invokes `solve_control()`.
  No optimized exact-path timing is present in these captures.

Consequently, the old exact-versus-control speed ranking must not be carried
over. Compare both entrypoints using a single matched optimized image,
the same frozen data and parameters, fresh captures, original scientific
gates, and repeated ordering before updating that claim. Applying this
general baseline optimization to only one communication path would be an
unfair comparison. The source changes also leave full-vector replication
and communication volume unchanged.

The reviewed snapshot contains one measured capture per arm. Its controller
stopped on a build-tree identity assertion before the repeat captures;
the precise runtime-generated additions are now reconciled, and the stop
record remains preserved. Repeatability and six-capture completion remain
pending at this review's evidence cutoff. Do not describe these values as
six-run averages or a completed repeated campaign yet.

The measured case is CHO105 frame zero, 15-by-7 PEs, on the Fabric Simulator.
Existing audit/trace and validation work remains inside parts of the timed
solver. This is a useful engineering improvement and a stronger baseline;
additional comparative and scaling evidence is needed for a research claim.

## Source anchors

- Frozen implementation: `package-v1/repo/experiments/006_cho105_sparse_wse/pe_m3_pcg_full_solve.csl`, lines 273, 323, 617, 1569.
- Frozen driver: `package-v1/run_profile.py`, explicit `solve_control` launch.
- Frozen scientific gates: `package-v1/repo/experiments/006_cho105_sparse_wse/run_m3_pcg_full_solve.py`, `validate_single_capture` at line 824.
- Patches: `generated-v1/vector210.patch` and `generated-v1/allbuffers.patch`.
- Raw evidence: `evidence-v1/captures/{0-baseline,1-vector210,2-allbuffers}/{raw.npz,result.json}`.
- Analyzer reviewed: `analyze_zero_fill.py`; package/build provenance: `evidence-v1/package_manifest.json` and `evidence-v1/experiment_builds.json`.

## Completion addendum, 2026-09-05

**Gate decision: PASS for the repeated CHO105 simulator buffer-fill
comparison.** The earlier first-three review is preserved above as a dated
evidence cutoff. Its repeatability and completion blockers are now resolved
by `evidence-complete-v1`.

| Arm | First capture cycles | Repeat cycles |
| --- | ---: | ---: |
| Baseline | 1,196,301 | 1,196,301 |
| `vector210` | 870,085 | 870,085 |
| `allbuffers` | 781,717 | 781,717 |

The complete six-capture analyzer was rerun locally without writing into
the evidence or package. Its returned result matches
`analysis-v1/analysis.json` exactly, including scientific validation,
provenance, timing, and repetitions. All 15 non-timing raw fields were also
compared independently across all six captures and are bitwise identical.

An independent scalar-integer timestamp decoder confirms repeat equality
after subtracting one common whole-start origin per capture. Every PE's
whole start/end and all 43 gather start/end records match within each arm's
pair. This checks timing distribution and inter-PE skew, beyond equality of
the headline totals. The result remains **414,584 cycles saved**, or
**34.655492% fewer cycles / 1.5303505x speedup** against baseline.

Provenance checks confirm that the initial three `raw.npz` and `result.json`
files and the historical `failure.json` are byte-for-byte preserved from
`evidence-v1`. Root `completed.json` and
`repeat-control-v1/completed.json` both report
`six-buffer-fill-captures-complete` with the original controller failure
preserved. The failure file records the earlier stop; it is not the final
campaign state. The completion decision is supported by all six validated
captures and the reconciled build identities, not the completion marker
alone.

Verified complete-evidence archive SHA-256:
`f10b44d1f69e73ca35ac8a5d2fac5f84f0d072434c3dda4a8e7991a11aa5fdda`.
Verified analysis SHA-256:
`d86067983d1184de70256a0eaf589ead89be8327590080b9922a2853caeaa7f4`.

The result is ready to share within its stated scope. Two matching simulator
captures per arm establish repeatability for this case; they do not establish
performance variability on physical hardware or generalization. The
algorithmic-novelty, diagnostic-workload, scaling, and matched optimized
exact/control baseline caveats above remain in force.
