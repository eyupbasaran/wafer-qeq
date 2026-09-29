# 64-PE generic paired SpMV: verified correctness

One compile and one simulator session completed successfully in the fresh
`/home/ubuntu/qeq-halo-generic-spmv-20260910-v1` namespace. No retry occurred.
All 13 readback arrays (20,032 words) and all 1,536 numerical values passed
independent bitwise and FP64-bound checks. All 18 driver checks passed.

The input is the 192-row principal slice of the authenticated water3000
matrix, with 7,180 stored entries. It is an algebraic implementation test,
not a separate physical 192-atom QEq system. The 64 PEs own three rows each.
Twelve bit-cut phases deliver 2,887 paired halo entries in 1,228 peer batches.
One-, two-, and three-entry packets all occur. Local-plus-remote and original
CSR accumulation differ in 253 words; each matches its declared reference.

Static ELF section ends range from 20,512 to 20,944 bytes. The application
declares 3,312 bytes of 32-bit arrays per PE; code, descriptors, scalars,
imported state and stack are separate. This does not qualify full-water fit.

Compilation and runtime orchestration took 24.60 and 109.28 seconds. These
durations are not simulated device-cycle measurements. The current diagnostic
kernel computes the product twice and is not a production timing baseline.

Default simulator trace streams totaled 5,214,824,504 bytes, and the returned
archive was 599,769,349 bytes. All files were preserved. A separate fresh
same-binary control will qualify trace suppression before larger operations.

Evidence: `device-evidence-v1/operation.json`, `runtime-output/result.json`,
and `review/actual-evidence-v1/result-corrected.json`. The initial independent
checker used the wrong fixture filename; its corrected local result is saved
separately. No remote rerun was performed for that checker correction.

Package SHA-256:
`9a700d750b08561261ad25653593e53238d737f4c59a912044e389409b9da3a8`.
Raw readback SHA-256:
`a6e4c44fe11705bdb70e6c135f196d094b40eae42fe71d62f3d02ee99f68f56c`.

This establishes implementation correctness for this case. It establishes
no speedup, complete solve, physical-hardware result or publication-level
contribution.
