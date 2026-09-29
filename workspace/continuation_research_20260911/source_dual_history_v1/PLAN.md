# Source-derived two-auxiliary history screen

Prospective specification. This is a reference-free local FP32 numerical screen of the standard source-derived method, not a native performance experiment or a claim that a strong quality-matched competitor has already been closed.

## Source and inputs

LAMMPS commit c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf; preserved `fix_qeq_reaxff.cpp` SHA256 4b73d235c90459b562a5844f6a03313c4a63619a0e496a6e3dda7d1b822edf03. The temporal input specifies tolerance 1e-6 and maxiter 400 (the constructor default 200 is overridden). Source landmarks: histories193–204, sequential solves626–628, predictors649–674, CG764–815, reconstruction/history851–879, reductions/helpers1036–1127.

Use the exact existing twenty solver-only H32/chi/B bundles, sequence SHA256 98f29d2dbb1a18c760f80018b6aff26803e12e31f152c062536bbde633172d8b. Steps997–1000 are paid bootstrap;1001–1016 are evaluation. Candidate code may read only solver bundles, sequence, its plan and pinned local software. It must not read reference vectors, captured source auxiliary histories, or prior candidate endpoints.

## Frozen model

Both four-slot auxiliary histories start at zero at997; index0 is newest. Every frame, including startup, uses `s0=4*(sh0+sh2)-(6*sh1+sh3)` and `t0=th2+3*(th0-th1)`. Each indicated operation rounds separately to FP32. Run s then t, Hs=-chi,Ht=-1, Jacobi B. Pay initial Hx for both, then ordinary recursive PCG with `sqrt(r^T B r)/||b||2 <= float32(1e-6)`. The source loop starts at1 and permits399 updates. Terminal preconditioning/rho/beta/direction work is paid before the next predicate. No refresh, restart, reference-based stopping or tolerance search.

Vectors, products and scalar arithmetic are FP32; scalar reductions are contiguous NumPy sums and SpMV is canonical full CSR SciPy. The controlling C++ is double precision with half-matrix scatter accumulation and MPI reductions. This model retains formulas/control flow, not bitwise stock arithmetic, compiler contraction, distributed communication or native memory layout.

Source vector-helper multiplications by explicit +1/-1 are represented as direct add/subtract operations; primitive counts describe this model, not literal C++ expressions. At loop exhaustion the endpoint remains ITERATION_CAP even if its terminal eta would pass. The model records that terminal eta as an added diagnostic (one square root/division) although the stock cap predicate short-circuits before evaluating it.

Form sum_s,sum_t,u=sum_s/sum_t and raw q=s-u*t. Finite source-target endpoints are committed to their own histories with literal descending four-slot copies, including final-frame storage. Charge quality does not alter those histories. If either auxiliary hits its cap or breaks down, stop the sequence and preserve partial evidence (departure from source's warning-and-continue cap behavior).

## Common check and failure meaning

After forming raw q, create a separate checked q by the same two-pass FP32 neutral projection used by the projected controls. This is an explicit added operation; raw s/t histories are unchanged. Pay one canonical-row FP32 Kahan Hq, project Hq+chi twice, normalize by the two-pass projected chi norm, and test online eta<=5e-7 and scaled neutrality<=2^-24. These are diagnostics, not auxiliary stopping triggers. A failed charge check does not rerun/refine either solve. Continue the source-derived screen through later frames to characterize its own histories, while marking the first failed charge check and all dependent endpoints as ineligible for a quality-matched sequence claim.

An independent saved-output audit must check every predictor, recurrence and first stopping crossing, H product, charge construction/projection, history dependency, code/input/output identity and cost. Offline gates for checked q: represented FP64 projected stationarity eta<=1e-6; max charge error<=1e-6 e; scaled neutrality<=2^-24. Report old absolute neutrality1e-10 e separately. Also evaluate raw q and true auxiliary residuals to distinguish a source stopping miss from reconstruction/projection effects. The audit may read preserved references and verify their equations; it must not solve a new system or call candidate code.

Only a fully accepted dependent sequence may enter a same-quality cost comparison. Otherwise report an accuracy/stopping qualification result, never a speedup denominator or novelty. Failure here does not indict production LAMMPS or exclude a reliable two-auxiliary FP32 baseline.

## Accounting and bounds

Count two initial products, all s/t Krylov products and the one added final Kahan check separately. Count source logical reductions (two initial per RHS, two per update, two reconstruction sums), initial/update inverse actions, RHS construction, predictor arithmetic, scalar divisions/square roots, vector arithmetic, added check work and literal history copies. Native collective cost and host elapsed time are not Cerebras performance. Setup B is paid in existing input preparation. Kahan model setup and traces remain host-only allocations.

One local candidate process under existing `local_once.py`, outer180s, inner170s inclusive wall/CPU; sampled RSS and output caps2GiB, per-update guard; no child process, retry, network or VM. At most40 auxiliary solves,15960 updates,16000 auxiliary H products plus20 final checks. Synthetic tests may precede the actual operation. Freeze reviewed code/plan hashes in exclusive launch evidence. One separate saved-output audit after candidate completion, independently bounded. Preserve all failures and pre-existing evidence. No parameter changes based on this screen's outcomes within this operation.

## Next decision

If common quality passes, compare paid costs to the qualified745 evaluation H products of linear-q. If it fails, use the saved residual decomposition to specify a separate quality-monitored auxiliary control before judging which formulation is better. Do not immediately optimize the projected solver on the basis of a failed competitor.
