# Synthetic test history

The first seven-test capture completed with six passes and one fixture-generation
error. The 65-row synthetic Laplacian did not return an online accepted candidate
under the unchanged original 200-update/5e-7 solver contract, before the new
replayer was called. This is not a mismatch in any real archived trajectory.

To exercise the restart branch without changing solver gates, the synthetic
fixture was replaced by a 33-row positive diagonal spectrum with identity FSAI.
The failed capture remains in `tests-capture-v1`. No original source, scientific
record or audit tolerance was altered. Real-data replay has not yet launched.

After the second capture passed, additional closed-schema and logical-count
checks were added. The third synthetic capture found that an initial-return
fixture omits the zero Krylov counter rather than serializing it as zero.
The audit was corrected to use zero defaults for those two optional zero-work
counters. Nonzero expected work still cannot pass if its counter is missing.
This is a demonstrated audit defect; the failed capture remains preserved.
