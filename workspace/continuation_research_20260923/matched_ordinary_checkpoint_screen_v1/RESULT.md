# Matched ordinary versus compensated saved-q55 product

Both native simulator calls completed, their complete evidence was retrieved and acknowledged, and the independent protocol/numerical audits finished. The VM remains on with its shutdown countdown cancelled. This result supersedes the live-run status in SESSION.md; session41781 is finished.

The comparison uses the identical represented 3,000-row matrix, permutation, saved q55 input, compiler/software, ownership, wrapper and timing boundaries. Only `hypersparse_spmv/pe.csl` differs between source inventories; all1008 other source files are identical. `paired-comparison-v1.json` binds the raw root time words and numerical metrics to the two actual runtime receipts.

| Measurement | Ordinary | Compensated |
|---|---:|---:|
| Instrumented operator interval, simulator cycles | 242,147 | 345,282 |
| Projected Hq error / norm(Pchi) | 7.0970e-7 | 2.6519e-7 |
| Host-FP64 projected residual proxy | 7.6348e-7 | 4.1074e-7 |
| Unchanged5e-7 product/proxy screen | Not accepted | Accepted |

Compensation lowers projected product error by a factor of2.676 and increases this interval by103,135cycles, or42.59%. This is one independent session per arm, not a statistical performance distribution. The interval includes reset, transpose and common collective wrapper costs; it does not isolate arithmetic instruction cost. It excludes PRECHECK, the final DONE broadcast and host readback. No full-solver speedup follows from these measurements.

The same input charges have independent projected residual3.5009e-7 and maximum charge error2.9534e-7. They already satisfy the independent endpoint gates and the5e-7 true-residual threshold. The ordinary product produces a larger residual estimate. That demonstrates a residual-evaluation accuracy issue at this saved vector, not failure of the charge solution. Native projection/norm/online acceptance were not executed in this operator screen.

The earlier ordinary historical interval249,380 was an unmatched comparison. Use242,147 for this matched pair. The different historical raw product is preserved; no repeatability claim is made.

Ordinary runtime receipt: `f9aa254bb120277e84ec4fe07072ac2ba0614fac6af87ed573e6f2d7232f25ff`. Compensated runtime receipt: `d1d2eabed7a56c4619e3bda3fb4a2cf613dab39ee574b361b7a08bc4f2357af6`.

Next native operation is the separately bounded resident ABI4 compile in `../resident_compensated_probe_v1/compile_control_v1`, live session55025. It is not a rerun of this experiment.
