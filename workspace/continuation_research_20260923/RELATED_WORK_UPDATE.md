# Research positioning check, 23 September

## Additional current Cerebras reference

Shah, Di and Becchi, *Exploring Sparse Matrix Multiplication Kernels on the Cerebras CS-3*, April 2026, studies SpMM and SDDMM. Its SpMM design streams sparse matrix chunks, uses distributed workers/accumulators, and reduces host-copy serialization by buffering outputs. Evaluation uses synthetic matrices, primarily 256 feature columns, and 50-run averages. This is relevant sparse-kernel and communication prior art, but differs from our resident single-vector constrained solver and numerical checkpoint question. Its timings are not a direct baseline for our simulator experiment. [Primary paper, sections 3.1 and 4.1](https://arxiv.org/html/2604.27985v1).

Our inference: sparse computation or 2-D mapping on Cerebras cannot support a novelty claim by itself. A useful contribution would need a measured solver-level accuracy/cost result under explicit memory limits. Avoid comparing our simulator cycles to this paper's CPU/device wall-time speedups.

## Prior solver work still constrains the claims

O'Hearn, Alperen and Aktulga's ICS 2019 QEq work already combines communication-reduced PIPECG with a sparse approximate-inverse preconditioner. Its preconditioner design exploits the matrix structure and amortizes construction across time steps. Reducing global reductions in QEq is therefore established prior art. [Primary paper](https://par.nsf.gov/servlets/purl/10110353); [authors' PuReMD repository and publication list](https://github.com/msu-sparta/PuReMD).

*Reproducibility strategies for parallel Preconditioned Conjugate Gradient* (2020) already studies ExBLAS and lighter floating-point expansions for accuracy and reproducibility. Compensation and more accurate residual arithmetic cannot be presented as new methods. [Primary article](https://doi.org/10.1016/j.cam.2019.112697).

## Effect on the current experiment sequence

The native compensated q55 screen and the P1 projection savings are useful implementation findings. Neither establishes a new numerical method. Continue with matched operator cost, repeated-call/reset qualification and a native accepted solve. The relevant end-to-end comparison must include ordinary versus accurate product counts, reduction costs, iteration/checkpoint changes, and all memory needed for the solver. A final claim needs more than nearby frames from one trajectory and must explicitly identify simulator-only evidence.
