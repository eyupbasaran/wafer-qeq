# Scientific decision after the checkpoint trace

No new solver convergence or performance result is recorded here. This is a
source-backed next-step note, prepared while the diagnostic compiler runs.

## If the carry advances steadily

The canonical Hq implementation serializes the 50 column blocks of each row
band, carrying 100 sums and 100 corrections eastward. This reproduces canonical
row-order Kahan arithmetic for an exact replay oracle. That arithmetic order is
an implementation qualification choice, not a mathematical requirement of QEq.
See checkpoint_probe_v1/candidate-full-v1/source/hypersparse_spmv/pe.csl around
2241-2259 and checkpoint_probe_v1/audit.py around 122-125.

The smallest alternative to evaluate is an ordinary-SpMV checkpoint product,
while preserving charge projection, fresh residual construction/projection,
Jacobi restart, and scientific acceptance thresholds. Merely changing the mode
argument is incorrect: mode also selects the input vector and solver callback.
See candidate-full-v1/solver_math.csl around 158.

Ordinary partial sums change association and do not reproduce canonical Kahan
bitwise. The new implementation audit must be specified prospectively. Keep
the independent represented-system endpoint checks unchanged: projected
residual <= 1e-6, maximum charge error <= 1e-6, neutrality <= 2^-24. The online
residual threshold remains 5e-7. If product error is e, residual error can include
P e, so a small computed residual alone cannot certify convergence.

Even a large speedup from removing our serial verification path would be an
engineering improvement against this implementation. It would not by itself
establish novelty or a paper result. A research comparison needs credible
baselines, matched accuracy, complete solves, and more than one system.

## Retained near-convergence fixtures

CPU-control directory:
C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1

output/vectors.npz SHA256:
d0f9f158bb4e3c338fbb9847b2cbb48dd13a567b5dc817d2efefcef1c21886b3.
last_q and checkpoint_q_after are FP32 permuted 3000-element vectors. Checkpoint
updates are 16, 32, 48, 52, 54, 55. Independent CPU residuals at updates 48, 54,
55 are approximately 9.46e-7, 5.59e-7, 3.50e-7. These are CPU evidence, not native
predictions. Use the near-threshold cases rather than only the early iterate.

The independent endpoint checker is
C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/validate_capture.py,
especially check_numerics(). It promotes represented H32 and q to FP64 for a
fresh true residual and checks against an independently audited KKT reference.

## Possible no-new-compile screening path

continuation_research_20260912/full3000_operator_v1/permutation-compile-v1/retrieved/build
contains a standalone arbitrary-input ordinary-SpMV operator with the same
matrix and permutation. Its geometry is 40x25, unlike the current solver's
50x30 geometry. A new frozen q fixture, host driver, transport and audit would
be required; the old driver is pinned to chi. No such operation is prepared or
authorized by this note. The test could screen numerical risk, but cannot
qualify the current 50x30 arithmetic association.

The current 50x30 solver start entrypoint overwrites the operator input as part
of PCG and is not an arbitrary-vector standalone Hq harness. The gamma112
ordinary-product audit is useful but does not by itself certify a near-zero
residual tolerance.

## If the trace stops advancing

Use TRACE_INTERPRETATION.md to select the occupied stage or sampled-column
interval. Finite absence is not proof of deadlock. Do not repeat an unchanged
timeout or weaken numerical criteria to obtain a passing result.

## Read-only review while the diagnostic runs

The frozen trace-v2 manifest is
6fa932e2aa9ed4fce0a408e1eb2b0442663220ab98204576448ef5a9e0b584ff.
All 1500 matrix-module hashes and active column-length sums were checked.
Column-zero blocks contain 785-890 nonzeros (mean 840.37). Columns 1-11
contain 763-931 per block (mean 840.50), and columns 12-49 contain 759-953
(mean 839.56). Each block has 60 active columns. Per row band, columns 1-11
contain 9097-9434 nonzeros, or 10.32-11.72 times that band's column-zero work.
There is no unusually dense hidden block in this interval. There are eleven
additional ordinary-sized scalar-Kahan blocks and transfers. These counts do
not predict cycles or exclude a protocol stall.

The source review found no definite first-transfer defect. The column-zero exit
marker precedes tag/state setup and transmission. East TX and west RX both
contain 201 words, adjacent colors match, and the receiver is armed before its
completion callback enters compute_block. Packet reuse follows TX completion.
Missing column-12 entry therefore does not locate a fault at the first transfer.
If another localization diagnostic is justified, sampling column 1 would narrow
this uncertainty. No such experiment is launched or authorized by this note.
