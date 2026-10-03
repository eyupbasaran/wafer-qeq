# Accepted CPU molecular-dynamics performance: 3 October research increment

This private archival checkpoint preserves the complete contents of
`research_1300_20261003_v1` at the recorded freeze time. It includes successful
and failed experiments, protocols, workers, build commands, binaries, wheels,
retrieved arrays, logs, and transfer receipts. The manifest enumerates every
included file. This is an increment, not a replacement for older QEq, CONP/ME,
or OpenMM evidence already archived in earlier private Releases.

Start with the manuscript and the paired-comparison JSON files. The headline
comparison is against a successfully converging projected-homogeneous control,
not an original solver endpoint that fails the numerical contract. The three
continuous 48-fs moving-electrode pairs at 19,200 electrodes give
2.141814–2.147685x; three continuous 1-ps pairs at 1,200 electrodes give
1.628420–1.655076x. These are observed ranges, not confidence intervals.
The additional 856-water/16-NaCl-pair composition gives 1.590832–1.618472x
in three accepted continuous 1-ps pairs, again with matched retained endpoints.
Equal-width, zero-Thomas–Fermi electrodes at a symmetric 1V difference give
1.689239–1.706119x in three further salt-containing1ps pairs. The complete
continuous evidence therefore comprises twelve registered paired runs.

The initial/final retained state hashes, energies, and full electrode
charge/gradient arrays match within these pairs. The continuous timing bracket
contains integration, charge solving and the unchanged internal native gates.
It excludes setup, initial solve, external endpoint observations and file I/O.
Independent gradients are retained at the endpoints only. Separate instrumented
trajectories supply stepwise observations; do not transfer that stronger
readback statement to the no-trace timing runs.

Read `tight_control_comparison_v1.json` and `_v2.json` together. Ordinary
tolerance tuning is not universally ineffective: official CG at internal
2.5e-5 passes all three fixed-outer-1e-4 frame checks. Its single-screen cost is
60.2042 s, versus 29.0299 s for the accurate homogeneous control and 13.8028 s
for the optimized arm. The accepted official setting was then frozen for
`practical_comparison_v1.json`: three balanced-order blocks, all27endpoints
accepted. Candidate speedups are2.099149–2.122499x over the matched accurate
control and4.339536–4.392943x over the tested officialCG configuration. This
shared-frame comparison is not an MD result, held-out parameter selection,
compiler-independent speedup or a global solver optimum.

Additional composition/regime protocols and their actual terminal outcomes are
included at the manifest cutoff. A protocol without a completed comparison is
not a result. Failures and unexecuted preparations must not be silently omitted
from an account of the campaign.

## Source and build boundaries

- OpenMM source revision: `b399af4725573963b46d6c1083fdcf7a37615857`.
- The retained Linux wheels target CPython 3.12 x86-64, not the Windows host's
  analysis Python. Do not try to load Linux libraries in Windows Python.
- Patch 01 establishes the instrumented accurate control and common safe
  scatter. Patch 02 is exact-zero work elision. Optional patch 03 is static
  direct-derivative scheduling, used with deterministic PME for fixed-thread
  reproducibility. Patch 04 removes hot-path tracing for the continuous
  one-thread measurements. Patch 03 and 04 were not tested together.
- Continuous baseline applies 01 then 04; optimized applies 01, 02 and 04.
- The measured libraries were compiled/relinked with compatible pinned
  objects. A new clean full-tree build and external independent reproduction
  have not been completed. Build commands, source/binary hashes and retained
  libraries make the actual execution inspectable; they do not prove portable
  regeneration merely by existing.
- Some intermediate object files were not transferred, as explicitly listed
  by the remote collector. Do not describe this package as a byte-complete VM
  image. It does contain the complete local research increment.

## Claims not made

No new Krylov theorem, equilibrium or material-specific prediction, GPU/WSE
result, exhaustive fastest-solver result, all-input IEEE equivalence, public
upstream approval, or guaranteed peer-reviewed publication is claimed.
Electrode-only actions, residual replacement and source-specific interaction
lists have prior art. The proposed contribution is the maintained-engine
diagnosis plus an accurate, reproducible implementation and measured actual-MD
cost reduction. Historical Cerebras results are not reinterpreted as a custom
full-size speedup.

## Reading layers

The Git tree contains source/protocols, manifests, compact result records and
the manuscript. The private Release contains the full raw increment ZIP.
`MANIFEST.json` and `ARCHIVE_RECEIPT.json` identify exact bytes. A successful
private upload is preservation, not scientific publication. The manuscript's
PDF compilation status is stated separately; source availability does not mean
that a PDF was rendered successfully.
`LATEX_STATUS.json` records the built-in compiler's platform-directory failure;
no verified PDF was produced. The readable manuscript source remains available.
