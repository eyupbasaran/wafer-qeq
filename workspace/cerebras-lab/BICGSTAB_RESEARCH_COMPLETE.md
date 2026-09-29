# Complete Research Record: f32 BiCGStab, CG, and Collectives on Cerebras

Last consolidated: August 3, 2026  
Primary experimental period: July 15-21, 2026  
SDK: Cerebras SDK 2.10.0  
Execution target: WSE-3 fabric simulator  
Arithmetic: float32 (`f32`)

## Technical summary

This research began with four practical questions: could the SDK's f32 BiCGStab example be built and run; what numerical and communication operations did it contain; did its reductions operate within PE rows/columns or over the whole two-dimensional PE region; and how did behavior change with matrix size and PE configuration?

The work ultimately produced four validated experiments, a complete teaching package, and a source-level clarification about two different collective implementations shipped with the SDK.

The main conclusions are:

1. **The official f32 BiCGStab example builds and runs successfully on the SDK 2.10.0 WSE-3 simulator.** Two official-driver SPD baselines and one deliberately nonsymmetric case converged in six iterations and passed independent numerical checks.
2. **The example is composed from SpMV, AXPY-style vector updates, local dot products, and global sum reductions.** At six iterations it performs 13 solver SpMVs, 31 timed solver dot/allreduce sequences, and 36 iterative vector-update passes, plus three initial residual vector passes.
3. **The phrase “the SDK collective” was too ambiguous.** The f32 BiCGStab example does not import the normal `collectives_2d` API. It imports a separate example library, `benchmarks/benchmark-libs/allreduce`, that explicitly implements row reduction, column reduction, and rectangle broadcast using lower-level fabric controls.
4. **The example-specific `benchmark-libs/allreduce` returns one result over the complete PE rectangle.** Its row, column, and broadcast operations are phases of one rectangle-wide allreduce. It is not restricted to square PE grids.
5. **The normal compiler-provided `collectives_2d` primitives are one-dimensional.** An x instance acts within one row and a y instance acts within one column. A rectangle-wide result must be composed explicitly from both axes.
6. **A separate BiCGStab variant using normal `collectives_2d` primitives was implemented and validated.** Because the unchanged compute PEs did not have enough static queue resources for both x and y instances alongside memcpy and the stock stencil, the final design used one zero-contribution helper column.
7. **On matched SPD problems, CG used fewer cycles than BiCGStab despite taking more iterations.** Across the fixed 4-by-6 scaling sweep, CG used 15.70-23.36% fewer device cycles because it performed fewer SpMVs, global reductions, and vector passes in total.
8. **The composed `collectives_2d` BiCGStab variant was slower than the example-specific allreduce control in all four matched cases.** Its overhead was 65.4%, 52.6%, 37.7%, and 23.9% for local z lengths 4, 8, 16, and 32. The absolute gap stayed close to 41,000 cycles.
9. **All timing conclusions are narrow.** They are single deterministic simulator observations on small problems and fixed PE layouts. They are not physical-wafer measurements, variance estimates, general scaling laws, or isolated collective microbenchmarks.

## 1. Original research brief and final status

| Original or added objective | Final status | Main evidence |
|---|---|---|
| Determine whether BiCGStab collectives are row/column-only or 2D-wide | Complete, with an important two-library distinction | Experiments 007 and 010 plus source inspection |
| Build and run the SDK's f32 BiCGStab example | Complete | Experiment 007 |
| Identify SpMV, AXPY, dot, and reduction components | Complete | Experiment 007 anatomy and teaching package |
| Run at least two configurations and record convergence, iterations, error, and runtime | Complete | 5-by-5-by-5 and 4-by-6-by-8 official baselines |
| Test a genuinely nonsymmetric matrix | Complete | Experiment 007 nonsymmetric extension |
| Compare CG and BiCGStab on identical SPD systems | Complete | Experiment 008 |
| Study problem-size growth on a fixed PE grid | Complete | Experiment 009 |
| Integrate normal `collectives_2d` into a separate BiCGStab variant | Complete | Experiment 010 |
| Benchmark it against the example-specific allreduce | Complete | Experiment 010 |
| Build beginner-to-advanced teaching material | Complete | `teaching/bicgstab-on-cerebras` |

## 2. Research timeline

| Date | Stage | What was accomplished |
|---|---|---|
| July 15, 2026 | Initial official example execution | The two prepared f32 BiCGStab baselines compiled and ran successfully. |
| July 20, 2026 | Independent reproduction | Both official baselines were rerun on the available SDK host and reproduced the iteration counts, final recursive residuals, cycles, device runtimes, and numerical checks. |
| July 20, 2026 | Nonsymmetric extension | A controlled unequal west/east stencil was generated and proved genuinely nonsymmetric before running BiCGStab. |
| July 20, 2026 | Matched CG comparison | The official CG host inputs were minimally adapted so CG and BiCGStab solved the same two SPD problems. |
| July 20, 2026 | Fixed-grid scaling | Four fresh matched CG/BiCGStab pairs were run at local z = 4, 8, 16, and 32 on a fixed 4-by-6 PE grid. |
| July 21, 2026 | Normal `collectives_2d` integration | A separate scalar sum-allreduce adapter was composed from normal x/y collective primitives, integrated into BiCGStab, and benchmarked against the example-specific allreduce. |
| August 3, 2026 | Consolidation | This single report was assembled from source, contracts, summaries, raw-record validation, and the teaching package. |

### 2.1 How the project unfolded operationally

The work proceeded in distinct stages:

1. We translated the initial checklist into four concrete deliverables: collective-scope analysis, an official-example build/run, a source-component map, and a multi-case benchmark record.
2. We established that the local Windows computer was suitable for authoring and analysis but not the available Cerebras SDK execution workflow. The existing configured Ubuntu cloud machine was therefore the practical target.
3. We considered whether to create or start another cloud machine, but retained the already configured one to avoid duplicating setup and cost. The machine was started outside this workspace and then accessed over SSH.
4. An initial SSH target later became stale because the machine's public address changed after restart. We selected the correct existing identity, reconnected at the updated address, and deliberately kept addresses and key material out of the research artifacts.
5. We first staged the SDK examples, scripts, contracts, and validators without running the simulator. This made setup reviewable before compute time was consumed.
6. We created a beginner-to-advanced teaching package covering linear systems, sparse matrices, SpMV, AXPY, dot products, reductions, CG, BiCGStab, source mapping, experiments, exercises, and result interpretation.
7. We then executed and validated the official BiCGStab baselines, added a genuinely nonsymmetric case, matched CG against BiCGStab on SPD inputs, and ran a four-size fixed-grid sweep.
8. A follow-up question exposed an important naming ambiguity: the BiCGStab example's allreduce and the normal `collectives_2d` API are different SDK components. We rechecked their import graphs and implementations before stating the distinction.
9. Finally, we built a separate BiCGStab backend from normal `collectives_2d` x/y primitives, solved the queue-resource issue with a helper column, ran four controlled backend pairs, and validated the complete evidence set.

At every stage, communication about the work was drafted locally for review rather than sent to an external channel.

## 3. Execution environment and why a remote Linux machine was used

### 3.1 Local and remote roles

The local computer was Windows. It was used for source inspection, experiment authoring, result retrieval, validation, reporting, and teaching material. The Cerebras SDK compiler/runtime and its containerized toolchain were available on an existing Ubuntu cloud machine, so compilation and WSE-3 simulation were performed there.

This was the practical low-cost choice because the existing machine already had the required SDK installation. We did not create a new environment or claim an exact cloud cost because the instance type and billing rate were not part of the saved research record. The operational recommendation was simply to use the already configured machine and stop it when idle.

The cloud machine's public address changed after a stop/start cycle. We reconnected using the updated address and the existing SSH identity. No private key material or machine credentials are stored in these research documents.

### 3.2 Verified SDK environment

The experiments used:

- SDK release 2.10.0;
- SDK image build `sdk-202604101435-4586d3f0d8` for the official baseline work;
- the `cslc` compiler;
- `cs_python` for the SDK runtime and simulator;
- WSE-3 architecture selection;
- an 850 MHz device clock for cycle-to-microsecond conversion.

The remote environment was sourced from a small environment file. Each experiment's setup script verified required commands and located the matching SDK examples before copying source into an experiment-local worktree.

### 3.3 Separation between setup and execution

Every experiment followed the same safety pattern:

1. `setup_remote.sh` discovered the SDK, copied or generated source, computed hashes, and performed static validation.
2. Setup deliberately did not compile or launch the simulator.
3. A separate run script created a unique result directory, compiled, ran, and captured evidence.
4. Summarizers rebuilt tables from raw logs.
5. Validators checked numerical, configuration, timing, and provenance conditions.

This separation mattered because it made it clear when expensive simulator work began and prevented a setup command from silently starting a long run.

### 3.4 Evidence discipline

The research scripts preserved, depending on the experiment:

- exact compile and run commands;
- source and generated-driver hashes;
- SDK and library hashes;
- input problem fingerprints;
- compiler and runtime logs;
- exit codes and success markers;
- simulator configuration/statistics;
- result vectors where the final harness serialized them;
- summary CSV/Markdown files;
- validation receipts and compact evidence archives.

Large simulator `stream0` traces were commonly 0.6-1.6 GB per run. Compact local archives excluded those large streams while retaining the source, commands, logs, metadata, ELF/simulator metadata, and summaries. The full trace trees were left on the remote machine.

## 4. Concepts needed to understand the work

### 4.1 The linear system `A x = b`

The goal is to find a vector `x` such that:

```text
A x = b
```

`A` is the matrix describing the operator, `b` is the known right-hand side, and `x` is the unknown solution. For a current approximation `x_k`, the residual is:

```text
r_k = b - A x_k
```

The residual measures how well the computed vector satisfies the equations. It is not the same as the forward solution error `x_exact - x_k`. A small residual usually indicates a good solve, but conditioning determines how directly residual size translates into forward error.

### 4.2 Sparse matrices and the seven-point stencil

The SDK example represents a three-dimensional nearest-neighbor operator. Each unknown interacts with:

- its center value;
- west and east neighbors;
- south and north neighbors;
- bottom and top neighbors.

That is a seven-point stencil. Most matrix entries are zero, so storing a dense `N`-by-`N` matrix would waste memory. The host constructs a CSR matrix for reference and validation, but the WSE kernel does not traverse generic CSR arrays. Each compute PE stores seven stencil coefficients and directly applies the structured operator.

Each PE owns one local z segment. For a grid with `height` rows, `width` columns, and `z` values per PE:

```text
N = height * width * z
```

For the fixed 4-by-6 grid used in the scaling work:

```text
N = 24 z
```

### 4.3 SpMV

SpMV means sparse matrix-vector multiplication:

```text
y = A x
```

In this experiment, the structured stencil performs the SpMV. Neighbor exchanges in the PE x/y plane are handled by the stock stencil library; z-neighbor work stays within the vector segment owned by a PE.

SpMV is usually a dominant solver cost because it moves vector values and neighbor data while performing relatively few arithmetic operations per value.

### 4.4 AXPY-style vector updates

AXPY is BLAS shorthand for:

```text
y = a*x + y
```

The CSL kernels express these operations with DSD vector moves, subtracts, and fused multiply-add operations such as `@fmacs`. BiCGStab uses six AXPY/FMA-style vector passes per iteration; CG uses three.

### 4.5 Dot products and why they need communication

A dot product is:

```text
x dot y = sum_i x_i*y_i
```

Every PE can compute only the contribution from its local z segment. Those local partial scalars must be summed across all participating compute PEs. That requires a global sum reduction, followed by distribution of the result to all PEs that need the scalar. The combined operation is an allreduce.

### 4.6 Reduce, broadcast, and allreduce

- A **reduce** combines values and leaves the result at a root.
- A **broadcast** sends one root value to every participant.
- An **allreduce** combines values from all participants and returns the combined result to all participants.

This research encountered two different SDK mechanisms that must not be conflated:

1. the BiCGStab example's source-level `benchmark-libs/allreduce` implementation; and
2. the compiler-provided normal `collectives_2d` API.

Their relationship and differences are explained in Sections 11 and 12.

### 4.7 Residual metrics used in the experiments

The recursive residual is updated inside the Krylov recurrence. The SDK scalar:

```text
xi = r dot r = ||r||_2^2
```

is copied to the host for convergence checks. The stopping condition is:

```text
sqrt(xi) / ||b||_2 <= 1e-3
```

equivalently:

```text
xi <= (1e-3 * ||b||_2)^2
```

Because f32 recurrence arithmetic can drift, later drivers also recomputed a fresh residual from the returned solution:

```text
r_fresh = b - A*x_returned
```

The relative backward error was:

```text
eta_inf = ||b-Ax||_inf / (||A||_inf*||x||_inf + ||b||_inf)
```

This asks how small a scale-relative perturbation would make the computed solution exact. The host/WSE infinity-norm discrepancy measures agreement between the host and device approximate implementations; it is not error to an exact solution.

## 5. CG and BiCGStab

### 5.1 Conjugate Gradient

CG is designed for symmetric positive-definite (SPD) matrices. SPD means:

```text
A = A^T
```

and:

```text
z^T A z > 0 for every nonzero z
```

CG exploits this structure to use a short, inexpensive recurrence. In the SDK implementation studied here, after `k` iterations it performs:

| Work item | CG total |
|---|---:|
| SpMVs | `1+k` |
| Timed solver-region global reductions | `1+2k` |
| Iterative vector-update passes | `3k` |

The initial `1` accounts for initial residual construction and its first squared norm.

### 5.2 BiCGStab

BiCGStab is a stabilized biconjugate-gradient method for general nonsymmetric systems. It retains a fixed shadow residual and uses a second correction controlled by `omega` to smooth the irregular convergence often associated with BiCG.

The unpreconditioned recurrence used by the SDK example is:

```text
Given b, x0, and tolerance
r_hat = b - A*x0
r = r_hat
p = r_hat
rho = r_hat dot r_hat

repeat:
    v = A*p
    alpha = rho / (r_hat dot v)
    s = r - alpha*v
    t = A*s
    omega = (t dot s) / (t dot t)
    x = x + alpha*p + omega*s
    r = s - omega*t
    rho_old = rho
    rho = r_hat dot r
    beta = (rho/rho_old)*(alpha/omega)
    p = r + beta*(p - omega*v)
    xi = r dot r
until converged
```

For `k` completed iterations, the studied implementation performs:

| Work item | BiCGStab total |
|---|---:|
| SpMVs | `1+2k` |
| Timed solver-region global reductions | `1+5k` |
| Iterative vector-update passes | `6k` |

Initial residual setup additionally performs one vector subtraction and two vector copies. Those three initial passes are inside the timed span but are not included in the `6k` iterative-pass column.

### 5.3 Why iteration counts cannot be compared directly

One CG iteration and one BiCGStab iteration do not represent the same work. In these SDK implementations:

| Per added iteration | CG | BiCGStab |
|---|---:|---:|
| SpMVs | 1 | 2 |
| Global dot/reduction sequences | 2 | 5 |
| Vector-update passes | 3 | 6 |

This is why nine or ten CG iterations were cheaper than six BiCGStab iterations in the matched SPD experiments.

## 6. Source anatomy of the official f32 BiCGStab example

| Source | Responsibility |
|---|---|
| [`benchmarks/bicgstab/run.py`](../sdk-examples-v2.10.0/benchmarks/bicgstab/run.py) | Builds the problem, runs a host reference, transfers data, launches device phases, checks convergence, validates, and reports timing. |
| [`benchmarks/bicgstab/bicgstab.py`](../sdk-examples-v2.10.0/benchmarks/bicgstab/bicgstab.py) | NumPy/SciPy host reference recurrence. |
| [`benchmarks/bicgstab/src/layout.csl`](../sdk-examples-v2.10.0/benchmarks/bicgstab/src/layout.csl) | Instantiates the PE rectangle, stencil library, memcpy, and example-specific allreduce. |
| [`benchmarks/bicgstab/src/kernel.csl`](../sdk-examples-v2.10.0/benchmarks/bicgstab/src/kernel.csl) | Host-callable f32 BiCGStab phases. |
| [`benchmarks/bicgstab/src/blas.csl`](../sdk-examples-v2.10.0/benchmarks/bicgstab/src/blas.csl) | Local f32 dot and norm primitives. |
| `benchmark-libs/stencil_3d_7pts` | Structured seven-point SpMV and PE-neighbor exchange. |
| [`benchmark-libs/allreduce`](../sdk-examples-v2.10.0/benchmarks/benchmark-libs/allreduce/pe.csl) | Example-specific rectangle allreduce state machine. |

### 6.1 Initialization path

The host launches:

```text
f_bicgstab_init
f_spmv_Ax
f_residual
f_init_rho
```

The device sets local vector lengths, computes `v=A*x0`, forms `r_hat=b-v`, copies it into `r` and `p`, computes the local `r dot r`, and globally sums the partials.

### 6.2 One iteration mapped to kernels

| Kernel phase | Main operation |
|---|---|
| `f_spmv_Ap` | `v=A*p` |
| `f_r0_dot_v` | local `r_hat dot v`, then global sum |
| `f_update_alpha_s_t` | compute `alpha`, update `s`, then `t=A*s` |
| `f_t_dot_s` | local `t dot s`, then global sum |
| `f_t_dot_t` | local `t dot t`, then global sum |
| `f_update_w_x_r_rho` | compute `omega`, update `x` and `r`, then global `r_hat dot r` |
| `f_update_beta_p_xi` | compute `beta`, update `p`, then global `r dot r` |

After the last phase, the host copies `xi` from the device and decides whether to launch another iteration.

### 6.3 Timing scope

The host-driven drivers synchronize clocks, call `f_tic`, run initialization and the convergence loop, and then call `f_toc`. The reported device cycles therefore include:

- post-`tic` local DSD initialization;
- initial residual work;
- all timed solver kernels;
- host-driven command sequencing;
- per-iteration device-to-host `xi` transfers used for convergence.

The pre-timer `f_sync` allreduce is outside the timed region. Compilation, simulator startup, later validation, and log collection are outside device cycles but appear in broader wall-time fields.

Device runtime in microseconds is derived from cycles:

```text
device_runtime_us = device_cycles / 850
```

It is not an independent timing sample.

## 7. Experiment 007: official f32 BiCGStab reproduction

### 7.1 Purpose

The first experiment established a trusted baseline by staging the unmodified SDK 2.10.0 f32 BiCGStab example and running two different PE/problem configurations. It also mapped the source to SpMV, vector updates, dots, and global reductions.

Primary record: [Experiment 007 README](experiments/007_official_bicgstab_f32/README.md).

### 7.2 Official-driver baseline cases

The standard coefficient profile was:

```text
west, east, south, north, bottom, top, center
-1,   -1,   -1,    -1,    -1,     -1,  6+j
```

The right-hand side was deterministic, the initial guess was zero, the tolerance was `1e-3*||b||_2`, and the iteration cap was 20.

| Case | PE grid | PEs | Local z | N | Nonzeros | Iterations | Recursive relative L2 | Backward error | Cycles | Device time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `square_5x5_z5` | 5 x 5 | 25 | 5 | 125 | 725 | 6 | 6.53038e-4 | 1.42005e-4 | 69,223 | 81.4388 us |
| `rectangle_4x6_z8` | 4 x 6 | 24 | 8 | 192 | 1,136 | 6 | 6.88694e-4 | 2.34419e-4 | 77,222 | 90.8494 us |

Both emitted `SUCCESS!`, exited zero, and stopped at the first iteration where `xi <= tol^2`. Their host/WSE solution discrepancies were `7.6294e-6` and `1.5259e-5` in infinity norm.

The July 20 reproduction matched the earlier July 15 iteration counts, final device values, cycles, device runtimes, residuals, backward errors, and host/WSE discrepancies. Only broad wall time changed, which was expected because it includes host and simulator orchestration.

### 7.3 The first matrix-class discovery

BiCGStab is a nonsymmetric-capable algorithm, but the two official-driver matrices were SPD. Exact symmetry, Cholesky factorization, positive minimum eigenvalues, and moderate condition numbers were verified. Therefore these runs demonstrated that BiCGStab executed correctly, but they did not yet test the algorithm on a genuinely nonsymmetric matrix.

This observation motivated two follow-ups:

1. construct a controlled nonsymmetric case; and
2. compare against CG, which is the natural cheaper method when SPD structure is guaranteed.

### 7.4 What the early collective finding actually meant

Source inspection showed that the example's imported `benchmark-libs/allreduce` performs:

```text
row reduction
-> last-column reduction
-> broadcast up the last column
-> broadcast west across every row
```

Thus the **example-specific allreduce** covers the full rectangular PE grid. The successful 4-by-6 case showed that the implementation is rectangular, not square-only.

At this stage, referring to it simply as “the SDK collective” created ambiguity. Later work established that the normal `collectives_2d` API is a separate SDK component with axis-local primitives. Section 11 resolves this terminology precisely.

## 8. Experiment 007 extension: genuinely nonsymmetric BiCGStab

### 8.1 Why this case was necessary

The official baselines were SPD, so they did not exercise the primary reason one might choose BiCGStab instead of CG. A generated copy of the official Python driver changed only the west/east coefficients and added matrix-property validation. The CSL solver, stencil kernel, and collective topology remained unchanged.

### 8.2 Controlled nonsymmetric construction

The new coefficients were:

```text
west, east, south, north, bottom, top, center
-0.75, -1.25, -1, -1, -1, -1, 6+j
```

For reciprocal x-neighbor entries, one direction is `-0.75` and the transpose entry is `-1.25`. Therefore `A != A^T`. Their average is `-1`, so the symmetric part `(A+A^T)/2` exactly matches the SPD baseline. The case is a controlled skew perturbation, not an unrelated matrix.

Recorded matrix checks included:

| Check | Value |
|---|---:|
| N / nonzeros | 192 / 1,136 |
| Nonzeros in `A-A^T` | 320 |
| `max(abs(A-A^T))` | 0.5 |
| Infinity norm of `A-A^T` | 1.0 |
| Relative Frobenius symmetry defect | 0.0720844 |
| Minimum strict diagonal-dominance margin | 0.75 |
| Symmetric-part difference from baseline | 0.0 |
| 2-norm condition number | 8.62353 |

### 8.3 Nonsymmetric result

| Metric | Result |
|---|---:|
| PE grid / local z / N | 4 x 6 / 8 / 192 |
| Iterations | 6 |
| Fresh relative L2 residual | 7.325754e-4 |
| Relative backward error | 2.60531e-4 |
| Host/WSE infinity discrepancy | 1.52588e-5 |
| Device cycles | 77,221 |
| Device runtime | 90.8482 us |
| Process / SDK status | 0 / `SUCCESS!` |

Iteration 5 remained above the squared tolerance and iteration 6 fell below it. The fresh residual independently confirmed convergence, so the result was not merely recursive-residual drift.

The one-cycle difference from the matched SPD baseline was not treated as a performance result. One run cannot establish that the matrix perturbation has no timing effect.

Primary record: [Nonsymmetric results](experiments/007_official_bicgstab_f32/NONSYMMETRIC_RESULTS.md).

## 9. Experiment 008: matched CG versus BiCGStab

### 9.1 Why the stock CG example could not be compared directly

The stock SDK CG host example used:

- a normalized nonzero initial guess; and
- a constant center coefficient of `6`.

The BiCGStab baseline used a zero initial guess and center `6+j`. Comparing them directly would have mixed solver choice with problem choice.

A guarded generator therefore produced `run_spd_comparison.py` from the official CG driver and changed only those two host inputs. The official CG CSL kernels remained byte-for-byte unchanged. The resulting CG and BiCGStab cases matched matrix, right-hand side, initial guess, precision, tolerance, maximum iterations, PE grid, stencil, example-specific allreduce, architecture, and timing pattern.

### 9.2 Exact comparison

| Case | Solver | Iterations | SpMVs | Global reductions | Iterative vector passes | Cycles | Device time |
|---|---|---:|---:|---:|---:|---:|---:|
| 5 x 5, z=5, N=125 | CG | 9 | 10 | 19 | 27 | 53,065 | 62.4294 us |
| 5 x 5, z=5, N=125 | BiCGStab | 6 | 13 | 31 | 36 | 69,223 | 81.4388 us |
| 4 x 6, z=8, N=192 | CG | 9 | 10 | 19 | 27 | 59,176 | 69.6188 us |
| 4 x 6, z=8, N=192 | BiCGStab | 6 | 13 | 31 | 36 | 77,222 | 90.8494 us |

CG used 23.342% and 23.369% fewer device cycles. Although it needed three more iterations, it still executed three fewer SpMVs, twelve fewer global reductions, and nine fewer iterative vector passes.

### 9.3 Numerical comparison

| Case | Solver | Recursive relative L2 | Fresh/recomputed residual infinity norm | Relative backward error |
|---|---|---:|---:|---:|
| N=125 | CG | 8.92065e-4 | 0.335216 | 3.56405e-4 |
| N=125 | BiCGStab | 6.53038e-4 | 0.133587 | 1.42005e-4 |
| N=192 | CG | 9.34363e-4 | 0.389361 | 2.87029e-4 |
| N=192 | BiCGStab | 6.88694e-4 | 0.317873 | 2.34419e-4 |

BiCGStab crossed the threshold farther and therefore ended with smaller terminal residuals in these two runs. That is stopping-threshold overshoot, not evidence that it is intrinsically more accurate. Both solvers met the same convergence target.

### 9.4 Solver-choice conclusion

For these SPD systems, CG is the better algorithmic choice because it exploits the matrix structure and completes less total work. BiCGStab remains valuable when the matrix is nonsymmetric or SPD cannot be guaranteed.

Primary record: [CG versus BiCGStab comparison](experiments/008_cg_vs_bicgstab_spd/COMPARISON_RESULTS.md).

## 10. Experiment 009: fixed-grid local-length scaling

### 10.1 Experimental design

The 4-by-6 PE grid, 24-PE count, solver sources, architecture, precision, tolerance, initial guess, matrix family, and collective route were fixed. Only local z length changed:

| Local z | N | Nonzeros | Condition number |
|---:|---:|---:|---:|
| 4 | 96 | 544 | 7.425 |
| 8 | 192 | 1,136 | 8.679 |
| 16 | 384 | 2,320 | 9.181 |
| 32 | 768 | 4,688 | 9.335 |

Each CG/BiCGStab pair was freshly generated and required both runtime problem fingerprints to match an independently pinned contract. Solver order alternated by case to reduce systematic ordering bias.

This is fixed-grid local-work/problem-size scaling. It is neither strong scaling nor weak scaling because PE count did not change.

### 10.2 Exact paired results

| z | N | Iterations CG/BiCG | SpMVs CG/BiCG | Reductions CG/BiCG | Vector passes CG/BiCG | Cycles CG/BiCG | CG savings |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 96 | 9 / 6 | 10 / 13 | 19 / 31 | 27 / 36 | 47,561 / 61,970 | 23.2516% |
| 8 | 192 | 9 / 6 | 10 / 13 | 19 / 31 | 27 / 36 | 59,180 / 77,222 | 23.3638% |
| 16 | 384 | 10 / 6 | 11 / 13 | 21 / 31 | 30 / 36 | 90,811 / 107,723 | 15.6995% |
| 32 | 768 | 10 / 6 | 11 / 13 | 21 / 31 | 30 / 36 | 141,961 / 168,726 | 15.8630% |

CG remained faster in every pair. Its advantage narrowed at z=16 and z=32 because CG needed a tenth iteration, increasing its total work.

### 10.3 Numerical validity across the sweep

| z | Fresh relative L2, CG | Fresh relative L2, BiCGStab | Backward error, CG | Backward error, BiCGStab |
|---:|---:|---:|---:|---:|
| 4 | 4.37608e-4 | 3.12145e-4 | 1.04759e-4 | 8.66318e-5 |
| 8 | 9.34392e-4 | 6.88697e-4 | 2.87029e-4 | 2.34418e-4 |
| 16 | 7.57959e-4 | 9.75346e-4 | 2.67363e-4 | 2.68104e-4 |
| 32 | 7.02141e-4 | 8.72952e-4 | 3.21721e-4 | 2.45925e-4 |

All fresh relative residuals were at most `1e-3`. Every matrix was exactly symmetric in the reconstructed representation, passed Cholesky, and had a positive minimum eigenvalue. All eight runs emitted `SUCCESS!`, exited zero, and converged before 20 iterations.

### 10.4 What grew and what did not

Increasing N eightfold, from 96 to 768, increased CG cycles by 2.984x and BiCGStab cycles by 2.723x over these four cells. This does not establish sublinear asymptotic complexity. It is consistent with fixed launch/communication costs being amortized as more local vector work is added, but four observations are insufficient for a general model.

Primary record: [Fixed-grid scaling results](experiments/009_cg_bicgstab_spd_scaling/SCALING_RESULTS.md).

## 11. The crucial collective clarification

### 11.1 Two different SDK components

The SDK contains both of the following:

| Component | Where it appears | Scope exposed to the caller | How it is used here |
|---|---|---|---|
| Example-specific `benchmark-libs/allreduce` | SDK benchmark examples | One full rectangle allreduce | Imported by the official f32 BiCGStab example and the CG example |
| Normal `collectives_2d` | Compiler-provided CSL library | One selected x row or y column per PE instance | Used by the new Experiment 010 adapter |

The official BiCGStab kernel imports:

```text
../../benchmark-libs/allreduce/pe.csl
```

It does not import `<collectives_2d/pe>` or `<collectives_2d/params>`.

The complete import list of the example-specific allreduce contains lower-level modules such as `<time>`, `<math>`, `<memcpy/memcpy_switches>`, and `<tile_config>`, but no `collectives_2d` reference. Its own state machine explicitly installs row-reduce, column-reduce, and broadcast states, then directly configures fabric routes and switches.

Therefore the most accurate wording is:

> The SDK includes `collectives_2d`, but the f32 BiCGStab example uses a separate example-specific allreduce implementation. Both are SDK components, but the example allreduce is not built on the normal `collectives_2d` API at the CSL source/API level.

### 11.2 Why the early and late findings do not contradict each other

The early source study correctly concluded that `benchmark-libs/allreduce` returns one result over the full PE rectangle. The later normal-API study correctly concluded that each `collectives_2d` primitive acts along one axis.

These are different statements about different libraries:

```text
example-specific allreduce call
    = already composed rectangle-wide operation

normal collectives_2d primitive
    = row-local x operation OR column-local y operation
```

## 12. Experiment 010: normal `collectives_2d` integration

### 12.1 Objective

The goal was to replace BiCGStab's reduction backend with a separate variant using the normal compiler-provided `collectives_2d` API, then benchmark it against the example-specific `benchmark-libs/allreduce` on the same controlled SPD cases.

The new adapter was intentionally limited to what this BiCGStab solver needs:

- one f32 scalar;
- sum operation only;
- `n == 1` and `op == ADD` assertions.

It is not a new native SDK allreduce and not a general vector/type collective implementation.

### 12.2 First design and the queue-resource blocker

The direct idea was to instantiate both x and y normal collective modules on every compute PE. Under the fixed WSE-3 resource assignments, this did not fit:

| Consumer | Static queues on a compute PE |
|---|---|
| memcpy | 0, 1 |
| one normal `collectives_2d` axis | 2, 3 |
| stock seven-point stencil | 4, 5, 6, 7 |

One `collectives_2d` axis needs two queues. Both axes would need four free queues, but only queues 2 and 3 remained after keeping memcpy and the stock stencil unchanged.

This does not prove that every conceivable redesign is impossible. It means a direct drop-in of both axes did not fit with these fixed stock assignments. Rewriting/remapping the stencil or making a broader resource redesign was outside the controlled comparison.

### 12.3 Helper-column solution

One zero-contribution helper PE was added east of every compute row:

```text
6 compute PEs per row                    helper

C00 -- C01 -- C02 -- C03 -- C04 -- C05 --> H0
C10 -- C11 -- C12 -- C13 -- C14 -- C15 --> H1
C20 -- C21 -- C22 -- C23 -- C24 -- C25 --> H2
C30 -- C31 -- C32 -- C33 -- C34 -- C35 --> H3
                                             |
                                             v y root
```

The compute region remained 4 rows by 6 columns, or 24 PEs. The communication region became 4 rows by 7 columns, or 28 PEs.

Resource placement became:

- compute PEs: memcpy queues 0/1, x collective queues 2/3, stock stencil queues 4-7;
- helper PEs: memcpy queues 0/1, x collective queues 2/3, y collective queues 4/5, no stencil.

The final switching-capable collective color IDs were x = 8/9 and y = 12/13. IDs 10/11 were not used because they were not valid switching-capable choices in this layout.

### 12.4 Rectangle-wide sum composition

Each scalar allreduce advances through four asynchronous phases:

1. `mpi_x.reduce_fadds` reduces every 7-PE row to its east helper. The helper contributes zero, so the value is the sum of the six compute PEs.
2. `mpi_y.reduce_fadds` reduces the four row sums down the helper column to the y root.
3. `mpi_y.broadcast` sends the global sum back to all helper PEs.
4. `mpi_x.broadcast` sends the global sum west across every row to all compute PEs.

The main adapter files are:

- [compute-side x endpoint](experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_x_endpoint.csl);
- [helper-side x/y root](experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_xy_root.csl);
- [zero-contribution helper program](experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/collectives_helper.csl);
- [collectives layout](experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/layout.csl);
- [BiCGStab kernel using the adapter](experiments/010_bicgstab_collectives_2d/variants/collectives_2d/src/kernel.csl).

### 12.5 Fair control design

Adding helpers only to the `collectives_2d` arm would have confounded backend choice with topology. The example-specific allreduce control was therefore also extended to the same 4-by-7 communication rectangle with the same zero-contribution helper column.

Both arms used:

- the same 4-by-6 compute PEs;
- the same 4-by-7 communication PEs;
- the same matrix, `b`, and zero `x0` fingerprint;
- the same f32 BLAS and stock stencil;
- the same host driver and convergence checks;
- the same timing boundaries;
- the same zero helper behavior;
- the same iteration count and derived work counts.

Backend execution order alternated by case.

### 12.6 Scope probe

Before timing, compute PE `(x,y)` contributed:

```text
1 + x + 6*y
```

This assigns the integers 1 through 24. Helpers contributed zero. A correct full-compute-grid sum is:

```text
1 + 2 + ... + 24 = 300
```

All eight final backend records returned minimum = maximum = 300 on the compute PEs. This proved that the composed scalar operation produced one rectangle-wide sum, not separate row or column results.

The probe proves the scope of this tested scalar ADD path. It does not prove that the adapter is a general allreduce for every type, length, or operation.

### 12.7 Exact performance results

All eight runs converged in six iterations and performed identical timed solver work: 31 reductions, 13 SpMVs, 36 iterative vector passes, and the same three initial residual passes.

| z | N | Example allreduce cycles | c2d cycles | Difference | c2d/example ratio | c2d overhead | Example time | c2d time |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 96 | 63,775 | 105,511 | 41,736 | 1.6544 | 65.4% | 75.029 us | 124.131 us |
| 8 | 192 | 79,122 | 120,759 | 41,637 | 1.5262 | 52.6% | 93.085 us | 142.069 us |
| 16 | 384 | 109,839 | 151,268 | 41,429 | 1.3772 | 37.7% | 129.222 us | 177.962 us |
| 32 | 768 | 171,257 | 212,259 | 41,002 | 1.2394 | 23.9% | 201.479 us | 249.716 us |

The example-specific allreduce control was faster in every matched case. The roughly constant absolute gap and shrinking percentage gap are consistent with a fixed collective-integration penalty being amortized by more local work. That is a descriptive interpretation, not a fitted performance law.

These control values should not be mixed directly with Experiment 009's original 4-by-6 BiCGStab values. Experiment 010 deliberately changed both arms to a 4-by-7 communication rectangle and added a scope probe and matched helper behavior.

### 12.8 Numerical equivalence

| z | Backend | Fresh relative L2 | Relative backward error | Host/WSE max discrepancy |
|---:|---|---:|---:|---:|
| 4 | Example allreduce | 3.1214066e-4 | 8.6635547e-5 | 3.8146973e-6 |
| 4 | `collectives_2d` | 3.1214074e-4 | 8.6636306e-5 | 3.8146973e-6 |
| 8 | Example allreduce | 6.8869645e-4 | 2.3442766e-4 | 7.6293945e-6 |
| 8 | `collectives_2d` | 6.8869950e-4 | 2.3441922e-4 | 1.5258789e-5 |
| 16 | Example allreduce | 9.7533565e-4 | 2.6812620e-4 | 3.0517578e-5 |
| 16 | `collectives_2d` | 9.7534389e-4 | 2.6810396e-4 | 3.0517578e-5 |
| 32 | Example allreduce | 8.7294901e-4 | 2.4590055e-4 | 9.1552734e-5 |
| 32 | `collectives_2d` | 8.7295868e-4 | 2.4595016e-4 | 6.1035156e-5 |

The largest cross-backend solution-vector difference was `9.15527e-5` in infinity norm. Different floating-point reduction order explains small bit-level solution differences; both answers independently passed the numerical gates.

Primary records: [Experiment 010 design](experiments/010_bicgstab_collectives_2d/DESIGN.md) and [Experiment 010 results](experiments/010_bicgstab_collectives_2d/RESULTS.md).

## 13. Problems encountered and how they were resolved

| Problem or ambiguity | Why it mattered | Resolution | General lesson |
|---|---|---|---|
| Windows local machine did not provide the SDK Linux execution environment | The compiler/runtime could not simply be treated as a native Windows program | Used the existing configured Ubuntu cloud host for compile/simulation and Windows for analysis/reporting | Separate authoring from the target toolchain when the SDK is platform-specific |
| Cloud public address changed after restart | Existing SSH target stopped working | Reconnected using the newly assigned address and existing identity | Treat public cloud IPs as ephemeral unless an elastic/static address is configured |
| “SDK All-Reduce” sounded like a unique built-in API | It obscured the fact that two distinct SDK mechanisms were being compared | Renamed the control as the BiCGStab example's `benchmark-libs/allreduce` | Name the exact library, not only the vendor or SDK |
| Early statement “the collective is rectangle-wide” seemed to conflict with later “collectives_2d is axis-local” | The statements referred to different libraries | Documented the separate import graphs and semantics | Resolve apparent contradictions by checking the concrete source dependency |
| Official baseline matrices were SPD | They did not test BiCGStab's nonsymmetric capability | Added a controlled west/east skew perturbation and property assertions | Verify the test matrix class instead of assuming it from the solver name |
| Stock CG inputs differed from BiCGStab | A direct timing comparison would not be matched | Generated a hash-guarded CG driver changing only `x0` and center coefficient | Solver comparisons require identical A, b, x0, tolerance, and layout |
| Direct x+y `collectives_2d` on compute PEs did not fit the fixed queue map | The stencil, memcpy, and two axes exceeded available static queues | Added a stencil-free east helper column that owns the y axis | Communication topology may need helper resources even when mathematics is unchanged |
| Candidate color IDs 10/11 were unsuitable for switching | The composed collective could not compile correctly with arbitrary color choices | Used switching-capable x colors 8/9 and y colors 12/13 | Hardware routing colors are capabilities, not interchangeable labels |
| Remote system Python lacked NumPy when validating Experiment 010 summaries | A validation-only dependency blocked the final receipt | Replaced NumPy-based binary solution loading with standard-library `struct` parsing | Keep audit tooling dependency-light when possible |
| The first local summary pass briefly saw only seven copied records | Files were summarized before the copy was fully complete | Re-ran after transfer completion and obtained all eight records with matching hashes | Do not validate a directory while evidence transfer is still in progress |
| Simulator trace files were very large | Copying every trace locally consumed time and storage | Preserved compact evidence locally and retained raw traces remotely | Define a compact evidence contract before large simulator campaigns |
| `setup-manifest.json` records `simulator_started:false` | It could be misread after successful later runs | Documented that it is a setup-time receipt, not final run status | Interpret metadata according to the lifecycle stage in which it was written |
| Re-running into the same Experiment 010 result tree would create duplicate case/backend keys | The summarizer intentionally rejects ambiguous duplicates | Require a fresh experiment directory or safe archive before a full repeat | Immutable result batches simplify auditability |

## 14. Validation and robustness strategy

### 14.1 Input identity

Later experiments serialized an independent problem contract and SHA-256 fingerprint of canonical `A`, `b`, and `x0` data. A pair was invalid if its runtime fingerprints differed from each other or from the pinned expected value.

The fixed-grid fingerprints were:

| z | N | Problem fingerprint |
|---:|---:|---|
| 4 | 96 | `ba6913d494f13a6e903bd183577250b61ad5c992ebd30004f273d32749ce769a` |
| 8 | 192 | `1b3e947792d5b38873b4e2492fac7f0427e27499a589e781a8f54d3e5f89cf57` |
| 16 | 384 | `8db0f1355712b4241734977193a4039927cc0a906060bda6d2e5ee8403ecd41a` |
| 32 | 768 | `1e84892467ab8f1d6682de5896e55ea173af76c167f5e49465a37038f1ecc88b` |

### 14.2 Numerical gates

Depending on the experiment, validators required:

- finite values and no NaN/infinity;
- process exit code zero;
- exactly one SDK `SUCCESS!` marker;
- contiguous iteration indices;
- convergence before the iteration cap;
- correct first stopping iteration;
- recursive norm arithmetic consistency;
- fresh relative residual at most `1e-3`;
- backward error at most `1e-3`;
- host/WSE solution agreement within the declared bound;
- for SPD cases, exact symmetry, positive Cholesky, and positive minimum eigenvalue;
- for the nonsymmetric case, nonzero `A-A^T`, unchanged symmetric part, and dominance/nonsingularity checks.

### 14.3 Performance attribution gates

Timing comparisons were accepted only when the compared records had:

- matching problem identity;
- matching convergence status;
- appropriate iteration/work accounting;
- the same timing definition;
- the same compute topology and backend-control topology within the pair;
- valid numerical results.

Experiment 010 additionally required equal iteration counts and equal derived SpMV, reduction, and vector-pass counts so the cycle difference could be attributed to the collective integration rather than solver work.

### 14.4 Integrity checks

The final Experiment 010 audit verified eight solution-file hashes against the logged SHA-256 values, all four pair IDs and alternating execution orders, exit codes, document links, and summary receipt hashes.

Its final receipt reported:

```text
valid: true
backend records: 8
matched pairs: 4
errors: []
```

with:

```text
backend_summary.csv  af05de2126437acc6ef1aee6c5a2e603e34f96431e4d83a2c6953d8e30b396d1
paired_summary.csv   801027380f89cc9c3dc6b1c47743ecda1480b461afb432b73d1f7e35e93c7143
```

## 15. What the evidence supports

The completed evidence supports these statements:

- The SDK 2.10.0 host-driven f32 BiCGStab example compiled and ran on the WSE-3 simulator.
- It converged on two SPD baselines and one controlled genuinely nonsymmetric case.
- Its main numerical components and exact per-iteration operation counts are identified in source.
- The example-specific `benchmark-libs/allreduce` is a complete rectangle-wide allreduce implemented with explicit row, column, and broadcast states.
- That example library does not import the normal `collectives_2d` API at the CSL source/API level.
- Normal `collectives_2d` x/y primitives are row/column-local.
- The new four-stage adapter produces the correct scalar global sum across the 24 compute PEs.
- CG used fewer device cycles than BiCGStab on all four matched SPD scaling cases, despite more iterations.
- The example-specific allreduce control used fewer cycles than the composed `collectives_2d` integration in all four matched BiCGStab cases.

## 16. What the evidence does not support

The completed evidence does not establish:

- physical WSE hardware performance;
- run-to-run variance or confidence intervals;
- a universal CG-over-BiCGStab performance rule;
- use of CG on nonsymmetric systems;
- general PE-count strong or weak scaling;
- a general asymptotic law from four local z values;
- isolated latency/bandwidth of one collective primitive;
- that every possible two-axis `collectives_2d` integration requires helpers;
- that the scalar ADD adapter is a general allreduce replacement;
- that the one-cycle SPD/nonsymmetric difference is meaningful;
- exact AWS cost.

## 17. Reproduction map

The following commands assume a fresh copy on a configured Linux SDK host. Setup scripts intentionally refuse unsafe overwrites, and some summarizers reject duplicate successful keys.

### 17.1 Official BiCGStab baselines and nonsymmetric case

```bash
cd ~/cerebras-lab/experiments/007_official_bicgstab_f32
./setup_remote.sh
./run_all.sh
./run_nonsymmetric.sh
```

### 17.2 Matched CG comparison

```bash
cd ~/cerebras-lab/experiments/008_cg_vs_bicgstab_spd
./setup_remote.sh
./run_all.sh
```

### 17.3 Fixed-grid scaling

```bash
cd ~/cerebras-lab/experiments/009_cg_bicgstab_spd_scaling
./setup_remote.sh
./run_all.sh
```

### 17.4 `collectives_2d` backend comparison

```bash
cd ~/cerebras-lab/experiments/010_bicgstab_collectives_2d
bash setup_remote.sh
bash run_all.sh
```

To revalidate a clean Experiment 010 result set without compiling or simulating:

```bash
python3 summarize_results.py --experiment-dir .
```

Expected result:

```text
Validated 8 backend records and 4 pairs.
```

## 18. Artifact index

### 18.1 Experiment 007

- [Overview](experiments/007_official_bicgstab_f32/README.md)
- [Implementation anatomy](experiments/007_official_bicgstab_f32/ANATOMY.md)
- [Official baseline results](experiments/007_official_bicgstab_f32/RESULTS.md)
- [Nonsymmetric result](experiments/007_official_bicgstab_f32/NONSYMMETRIC_RESULTS.md)
- [Validation record](experiments/007_official_bicgstab_f32/VALIDATION_20260720.md)

### 18.2 Experiment 008

- [Overview](experiments/008_cg_vs_bicgstab_spd/README.md)
- [Technical comparison](experiments/008_cg_vs_bicgstab_spd/COMPARISON_RESULTS.md)
- [Validation report](experiments/008_cg_vs_bicgstab_spd/VALIDATION_REPORT.md)
- [Portable HTML report](experiments/008_cg_vs_bicgstab_spd/comparison/report/CG_vs_BiCGStab_SPD_report.html)

### 18.3 Experiment 009

- [Overview](experiments/009_cg_bicgstab_spd_scaling/README.md)
- [Scaling results](experiments/009_cg_bicgstab_spd_scaling/SCALING_RESULTS.md)
- [Input contract](experiments/009_cg_bicgstab_spd_scaling/input_contract.json)
- [Validation record](experiments/009_cg_bicgstab_spd_scaling/report/VALIDATION_RECORD.md)
- [Portable HTML report](experiments/009_cg_bicgstab_spd_scaling/report/Fixed_Grid_CG_BiCGStab_Scaling_report.html)

### 18.4 Experiment 010

- [Overview](experiments/010_bicgstab_collectives_2d/README.md)
- [Design](experiments/010_bicgstab_collectives_2d/DESIGN.md)
- [Results](experiments/010_bicgstab_collectives_2d/RESULTS.md)
- [Experiment contract](experiments/010_bicgstab_collectives_2d/experiment_contract.json)
- [Input contract](experiments/010_bicgstab_collectives_2d/input_problem_contract.json)
- [Backend summary](experiments/010_bicgstab_collectives_2d/results/backend_summary.csv)
- [Paired summary](experiments/010_bicgstab_collectives_2d/results/paired_summary.csv)
- [Validation receipt](experiments/010_bicgstab_collectives_2d/results/validation.json)

### 18.5 Teaching package

The complete beginner-to-mastery package is at [BiCGStab on Cerebras](teaching/bicgstab-on-cerebras/README.md). It includes:

- an eight-session plan and one-day workshop;
- a student guide and instructor guide;
- lab manual;
- equation-to-source walkthrough;
- exercises and solutions;
- glossary and cheat sheet;
- results-interpretation guide;
- matched CG/BiCGStab lesson;
- fixed-grid scaling lesson;
- slide deck and further reading.

One correction should be carried into any future teaching revision: whenever older material says “the SDK collective is rectangle-wide,” it should say “the BiCGStab example's `benchmark-libs/allreduce` is rectangle-wide.” The normal `collectives_2d` primitives are axis-local.

## 19. Recommended next experiments

The most useful next steps are:

1. **Repeat run-only measurements.** Use multiple repetitions per cell to quantify simulator variability and stabilize timing comparisons.
2. **Build a scalar collective microbenchmark.** Time the example-specific allreduce and the composed `collectives_2d` path without the solver, while preserving identical topology and payload.
3. **Sweep PE topology separately.** Vary PE count and rectangle aspect ratio without simultaneously changing matrix family, conditioning, or local z.
4. **Test more matrix classes.** Add controlled nonsymmetry strength, conditioning, and sparsity panels.
5. **Study preconditioning.** Neither CG nor BiCGStab was preconditioned in these experiments.
6. **Investigate resource remapping.** Determine whether a redesigned stencil or alternative queue allocation can host both `collectives_2d` axes on compute PEs without helpers.
7. **Test larger collective payloads.** The current adapter supports one f32 ADD scalar only.
8. **Run on physical WSE hardware if available.** Simulator conclusions should be revalidated before hardware-performance decisions.

## 20. Final answer to the original collective question

The correct answer depends on which collective implementation is being discussed:

> The f32 BiCGStab example uses its own `benchmark-libs/allreduce`, which explicitly composes row reduction, column reduction, and broadcast into one full-rectangle allreduce. It does not use the normal `collectives_2d` API. The normal `collectives_2d` primitives themselves operate within individual PE rows or columns; a rectangle-wide allreduce must be composed from both axes.

That distinction is the central communication result of the research.
