# Contribution boundary after the additional primary-source check

[Guo, de Sturler and Warburton, AMP-PCG (2025)](https://arxiv.org/html/2505.04155v1)
already use an attainable-accuracy indicator and residual-gap estimates to choose
precision for PCG vectors and matrix-vector products. They distinguish effects
on final accuracy from effects on convergence and report a GPU implementation.
Consequently, using accurate residual evaluations and cheaper inner products is
an established numerical design principle. Our current FP32 compensation policy
does not establish a new mixed-precision method or a comparable performance claim.

[Shah, Di and Becchi, Exploring Sparse Matrix Multiplication Kernels on the
Cerebras CS-3 (2026)](https://arxiv.org/html/2604.27985v1) develops CSL SpMM/SDDMM
kernels, sparse storage and host-streaming optimizations, including a study of
memory/scaling limits. Its kernel and application scope differs from a resident
charge-constrained solve, but it rules out broad novelty claims about sparse
matrix kernels, compressed storage or communication optimization on Cerebras.

The useful current question is narrower: how do a fixed arithmetic-accuracy
contract, row ownership and communication schedule change the total cost of an
independently accepted constrained QEq solve? Today's timestamp profile is an
engineering prerequisite for that question. Improving a weak baseline, adopting
known constrained CG or applying standard vector-product chunks is insufficient
by itself. A later claim requires matched accepted-solve cost, realistic memory
constraints and a meaningful regime where the selected design beats these
alternatives. Simulator evidence must remain labelled as simulator evidence.
