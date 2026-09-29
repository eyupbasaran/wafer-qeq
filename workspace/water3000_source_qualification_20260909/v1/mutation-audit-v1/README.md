# Real-frame validator mutation audit

Result: `PASS_MUTATION_AUDIT`. The unaltered captured water frame passed. Eight targeted negative mutations failed at their intended gate or parser condition: charge perturbation, nonzero predictor, final-s perturbation, capped iteration count, wrong fix ID, perturbed candidate edge, missing candidate edge, and wrong native t-RHS sign.

The source export was parsed once. Mutations operated on small copied arrays/metadata or one temporary candidate CSR copy. Original raw export, stock/exporter dumps, candidate files, and validator code were SHA-256 checked before and after and remained unchanged. No SSH connection, LAMMPS process, simulator, compiler, or trajectory integration was invoked.

The first local interpreter invocation used the bundled Python, which lacks SciPy; it failed immediately at import with `ModuleNotFoundError: No module named 'scipy'`, before any input read or intent/result write. The completed audit used the existing Python 3.11 installation with SciPy, bytecode writes disabled, and OpenBLAS/OMP thread counts set to one. No dependencies were installed. The completed host audit took approximately 7.61 seconds; this is validator wall time, not performance evidence.

These are finite negative controls, not an exhaustive proof of validator correctness. The RHS parser control preserves only the original header and first atom with a changed sign; its specific sign-error exception is required, so a generic truncation failure cannot count as success.
