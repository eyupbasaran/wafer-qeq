# Accurate CPU charge solving with actual moving-electrode MD

The new result is a measured reduction in accepted computation cost, not just
another stopping-condition counterexample. Exact-zero work elision accelerates
an already accurate projected-homogeneous OpenMM CPU control while retaining
its recurrence, native numerical threshold, physical model and charge constraint.

This is a software/numerical-engineering manuscript candidate. A private GitHub
checkpoint is not peer-reviewed publication, and acceptance is not guaranteed.

## Primary completed observations

| Experiment | Scope | Paired speedup | Main retained equality |
|---|---|---|---|
| Continuous moving-electrode MD | 19,200 electrodes / 61,824 particles, 48 fs, three new thermal seeds | 2.141814–2.147685x | All initial/final state hashes, energies and electrode arrays match |
| Continuous moving-electrode MD | 1,200 electrodes / 3,864 particles, 1 ps, three new thermal seeds | 1.628420–1.655076x | All initial/final state hashes, energies and electrode arrays match |
| Continuous salt-containing MD | 1,200 electrodes / 3,800 particles, 856 SPC/E waters and 16 NaCl pairs, 1 ps, three seeds | 1.590832–1.618472x | All initial/final state hashes, energies and electrode arrays match |
| Equal-width, zero-TF, symmetric-1V salt-containing MD | 1,200 electrodes / 3,800 particles, 1 ps, three seeds | 1.689239–1.706119x | All initial/final state hashes, energies and electrode arrays match |
| Instrumented moving-electrode MD | 19,200 electrodes, 48 fs, one pair | 2.117238x | All 49 sampled stepwise state hashes/native gates; endpoint full forces/energies match |
| Six shared frames | 19,200 electrodes, CPU1/PME1, three order-rotated pairs | 2.105691–2.127308x | Charge/gradient words and full solver traces match |
| Three shared frames, three sizes | 1,200 / 4,800 / 19,200 electrodes | CPU1: 1.632–2.138x; deterministic CPU4: 1.211–1.667x | Within-pair charges/gradients/traces match |

The ranges are the observed paired ranges, not confidence intervals. All primary
matched endpoints satisfy the same stored-float32 native RMS threshold 1e-4.
The continuous runs retain internal full-model residual gates, but externally
read the initial/final gradients only. Their timing starts at one uninterrupted
`integrator.step(...)` and ends at the immediate charge return; initial solve,
setup, external readback and serialization are outside the bracket. Do not call
this complete setup-to-return latency or claim an independent observation of
every intermediate continuous-MD state.

The largest continuous trajectories are 48 fs, not 1 ps. The 1-ps horizon is at
the smaller size. Models have moving electrode atoms and fixed anchors, not
only fixed electrodes for which a precomputed Matrix solver would suffice.
These short segments are not equilibrium or material-property predictions.
All measurements use the same four-vCPU Linux host, exposing an Intel Xeon
Platinum 8488C, with GCC 13.3.0, glibc 2.39 and Python 3.12.3. CPU1/PME1
applies to the primary continuous-MD experiments. This is not cross-host
performance replication.

## A meaningful practical control, not a straw baseline

The unmodified official CG can meet the outer 1e-4 gate on all three exposed
large-system frames by setting its internal tolerance to 2.5e-5. That accepted
setting was frozen before three balanced-order timing blocks. All nine
three-frame sequences (27 endpoints) pass the same outer gate. Including
external native acceptance, the candidate is **2.099149–2.122499x** faster than
the matched accurate homogeneous control and **4.339536–4.392943x** faster than
the tested tolerance-tuned official CG configuration. Approximate sequence
times are 14, 29 and 60 seconds, respectively.

The matched homogeneous/candidate charge and gradient hashes agree throughout.
The official history need not match those charges; it satisfies the same
accuracy requirement. Inputs were exposed during the preceding screen, not
held out, and no global solver optimum is asserted. The official wheel and
separately linked research builds have distinct provenance; the4.34–4.39x
comparison is not compiler-independent. **It is not an MD speedup.** The
primary actual-MD comparison remains against the stronger matched accurate
control, not the official solver's rejected endpoints.

At internal 5e-5, CG passes one of three points and PCG passes none. PCG at
2.5e-5 returns two rejected points before the 180-s sequence cap. Four
decade-tightened configurations also hit their 180-s caps; one returned point
fails acceptance. A wall bound is not proof of mathematical nonconvergence.

## What is new in the evidence and what is not claimed

The combined case contains a direction-scale-dependent success exit, lost
small actions from affine-gradient subtraction, a retained four-thread
repeatability failure, an accurate homogeneous-action control, isolated
source-aware direct-space/PME work elision, and actual matched MD timings.
Homogeneous actions, residual replacement, double scalar reductions and
electrode-specific interaction lists have prior art. Their invention is not
claimed. Nor is the native CPU gradient equated with an exact or Reference
Hessian.

The decisive limitations are one host, a model-electrode/SPC/E force-field
family, short non-equilibrium trajectories, no independent external replay,
no GPU/WSE implementation, and no clean full-tree build qualification. The
measured builds use compatible pinned object relinking. Bitwise equality is
finite-input evidence, not an all-input IEEE proof. A fixed-thread deterministic
derivative operator is not a promise of cross-thread equality.

## Entry points

- [Manuscript source](evidence/research_1300_20261003_v1/manuscript_v1.tex)
- [Continuous large-system MD](evidence/research_1300_20261003_v1/production_md_comparison_v2.json)
- [Continuous 1-ps MD](evidence/research_1300_20261003_v1/mobile_1ps_comparison_v1.json)
- [Continuous salt-containing MD](evidence/research_1300_20261003_v1/saline_md_comparison_v1.json)
- [Equal-width, zero-TF, 1V electrode regime](evidence/research_1300_20261003_v1/uniform_metal_md_comparison_v1.json)
- [Shared-frame work-elision ablation](evidence/research_1300_20261003_v1/zero_work_comparison_v1.json)
- [Size and deterministic-thread comparison](evidence/research_1300_20261003_v1/scale_thread_comparison_v1.json)
- [Original practical control screen](evidence/research_1300_20261003_v1/tight_control_comparison_v1.json)
- [Additive intermediate-tolerance screen](evidence/research_1300_20261003_v1/tight_control_comparison_v2.json)
- [Balanced accepted-solution comparison](evidence/research_1300_20261003_v1/practical_comparison_v1.json)
- [Instrumented patch manifest](evidence/research_1300_20261003_v1/research-patches-v1/MANIFEST.json)
- [No-hot-path-tracing patch manifest](evidence/research_1300_20261003_v1/research-no-trace-patch-v1/MANIFEST.json)
- [Reproduction map and its limits](evidence/research_1300_20261003_v1/REPRODUCTION_GUIDE.md)
- [Full increment manifest](MANIFEST.json), [archive receipt](ARCHIVE_RECEIPT.json), [package scope](PACKAGE_README.md)

The four continuous campaigns comprise twelve registered seed pairs, not
independent material samples. Protocols alone do not count as results.
All attempts, including the mixed-CPU-library observer crash and
the default-four-thread rejection, remain in the full archive.

## Preservation and authorship boundary

The private Release is
[`openmm-accepted-cpu-md-20261003-v1`](https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-accepted-cpu-md-20261003-v1).
The readable layer is additive on `research/openmm-accepted-cpu-md-20261003-v1`
and `main`; old non-main refs are preserved. Its upload receipt is recorded
only after server-side asset hashes agree. Human authorship, external review,
venue choice, public maintainer contact and submission remain separate
decisions. This archive does not initiate any of them.
