# Cerebras + Chemistry Research History

**Project:** WaferQEq and its supporting Cerebras WSE-3 kernel/compiler research  
**Owner:** Eyüp Başaran (`eyupbasaran`, `ebasaran21@ku.edu.tr`)  
**Period covered:** June 2026 through 3 August 2026  
**Execution platform:** Cerebras SDK 2.10.0, WSE-3 target, primarily Fabric Simulator  
**Repository policy:** private GitHub repository, Apache-2.0 for reviewed original code, separate provenance/licensing boundaries for SDK and chemistry inputs  
**Document status:** retrospective research record; it describes completed results, rejected attempts, source-only work, and the current unfinished checkpoint

---

## 1. Technical summary

This research began as a broad search for chemistry experiments that could be meaningfully evaluated with the Cerebras WSE-3 Fabric Simulator. The starting repository had no chemistry application. It contained a growing set of CSL learning kernels and reusable linear-algebra/communication components: host/device copies, vector arithmetic, local-memory probes, routing, stencil SpMV, collective reductions, CG, and BiCGStab. We first established what those components actually did and what the simulator could and could not support.

The first chemistry-oriented review suggested small Lennard-Jones, Poisson, molecular-dynamics, reaction-diffusion, kinetics, lattice, and tight-binding experiments. A deeper literature and architecture review then rejected generic molecular dynamics, ordinary PME/Ewald, and generic machine-learned potentials as insufficiently differentiated. Three larger research directions survived:

1. **WaferQEq:** a topology-aware, trajectory-coherent, fused dual-right-hand-side charge-equilibration engine for ReaxFF and charge-aware machine-learned potentials.
2. **Wafer-Maxwell:** a strictly local, FFT-free electrostatics engine based on auxiliary electrodynamics.
3. **WaferWE:** a device-resident weighted-ensemble engine for rare-event chemical kinetics.

WaferQEq was chosen because it had the best combination of chemistry importance, WSE architectural fit, falsifiability in the simulator, and reuse of our validated solver work.

The WaferQEq work then progressed through four distinct layers:

- **Numerical layer:** independent FP64 KKT oracle, direct and iterative dual-RHS solvers, residual-reliable convergence, charge/energy/dipole checks, conditioning tests, and trajectory warm starts.
- **Chemistry layer:** generated QEq-like trajectories, a real 17-atom C5H12 ReaxFF trajectory, and an exact sparse 105-atom CHO ReaxFF trajectory.
- **WSE simulator layer:** one-PE f32 PCG, a 105-PE sparse dual SpMV, a distributed two-RHS QEq solve, a full 16-frame device replay, exact-vs-allreduce exchange experiments, dual-RHS batching, and six reciprocal PE geometries.
- **Compiler/reproducibility layer:** a schedule IR, exact tiny scheduling oracles, heuristic scheduler studies, a minimal generic CSL backend, and a progressively hardened chain of source, Linux, toolchain, compiler, and evidence-custody gates.

The central completed scientific result is nuanced and useful:

> Wafer-native exact routing can reduce modeled communication traffic by roughly 71–75%, yet still be slower in Fabric Simulator cycles than the SDK allreduce control. The schedule, message granularity, task activation, DSD transfer structure, and geometry matter at least as much as payload word-hops. Co-packing the two QEq right-hand sides consistently recovers part of that latency deficit, including across all six tested 105-PE rectangles, but it has not yet beaten the SDK control.

The project has therefore produced substantial, defensible simulator evidence and a strong negative systems result. It has **not** yet produced a complete strong-conference paper. The most important missing pieces are chemistry-family breadth, system-size scaling, trajectory-level communication measurements, a target backend that cleanly advances through the current compile gate, and physical WSE-3 measurements for any hardware-performance claim.

At the current checkpoint, D0R5 is an uncommitted, compiler-free repair of the Experiment 016 target compile workflow. It keeps the exact D0R4 WaferQEq target bytes unchanged and changes only file-creation permissions by enforcing `umask 0077`. A final documentation audit on 3 August reran its focused checks: lint passed, eight files still required formatting, and the tests reported **60 passed, 14 failed, 5 skipped**. The failures are concentrated in the terminal identity/output-custody failure path. D0R5 therefore needs another source-level repair before formatting, full qualification, a clean commit/tag/bundle, Ubuntu validation, and fresh explicit approval. No D0R5 compiler, simulator, runtime, or WSE invocation has occurred.

---

## 2. How to read this document

The following status labels are used throughout:

- **Completed:** implemented, executed, validated, and retained with evidence appropriate to the stated claim.
- **Simulator-completed:** completed on Fabric Simulator; this does not imply physical WSE-3 performance.
- **Source-complete:** implemented and locally tested, but not accepted by the relevant external compiler/runtime gate.
- **Design-only:** protocol, model, or source concept exists, but no qualifying execution result exists.
- **Rejected:** a fail-closed gate found a defect; the result is retained as negative evidence and is not promoted.
- **Prospective:** future work whose one-shot namespace or execution authority has not been activated.

The project intentionally separates three types of time:

- **Device cycles:** synchronized timestamp-counter cycles in a declared CSL region. This is the primary simulator comparison metric.
- **Derived device microseconds:** cycles divided by the modeled 850 MHz clock. This is only a unit conversion of simulator cycles.
- **Host wall time:** compilation, simulator startup, host work, transfers, and operating-system scheduling. This is operational evidence, not WSE runtime.

---

## 3. The starting point: learning and validating the WSE programming model

Before chemistry was selected, the `cerebras-lab` repository was used to learn the SDK and build a trustworthy base. This work started in June 2026.

### 3.1 Early kernels

| Experiment | What we built or tested | What it established |
|---|---|---|
| `000_official_gemv01` | The official one-PE GEMV example | Basic CSL layout/PE/host anatomy and SDK workflow |
| `001_single_pe_constant` | A one-PE program returning `42` | Smallest end-to-end custom CSL program |
| `002_copy_roundtrip` | f32 and u32 host-to-device/device-to-host copies | Symbol export and memcpy correctness |
| `003_single_pe_vector_transform` | `y = 2x + 1` | Local vector arithmetic and DSD-style processing |
| `004_local_memory_budget` | Compile/run sweep over local array length | Practical per-PE memory boundary |
| `005_single_pe_saxpy` | `y = a x + y` | A standard vector kernel and f32 validation |
| `006_official_gemv06_routes1` | Explicit two-PE route/color data movement | Basic fabric routing and visualization |

The memory experiment was particularly useful. Three f32 arrays at `N=2048` require 24,576 raw bytes and compiled/ran, while `N=4096` requires 49,152 raw bytes and failed once code and runtime overhead were included. This was not a universal PE-memory specification, but it warned us to treat local state as a hard design constraint rather than assume the raw SRAM capacity was fully available to arrays.

### 3.2 Distributed BiCGStab

We then exercised the official f32 BiCGStab implementation on SDK 2.10.0/WSE-3 Fabric Simulator.

| Case | PE grid | Local z | Matrix order | Iterations | Timed cycles | Fresh/host checks |
|---|---:|---:|---:|---:|---:|---|
| Square | 5×5 | 5 | 125 | 6 | 69,223 | Passed |
| Rectangle | 4×6 | 8 | 192 | 6 | 77,222 | Passed |

The 4×6 case verified that the collective supported independent width and height. Its row reduction, column reduction, and broadcasts formed one full-rectangle allreduce; it was not a set of independent row-only or column-only collectives. A separate nonsymmetric 4×6 case also converged in six iterations at 77,221 cycles with a freshly recomputed relative L2 residual of approximately `7.33e-4`, establishing that we had exercised a case for which ordinary CG was not applicable.

Source: [`cerebras-lab/experiments/007_official_bicgstab_f32/RESULTS.md`](cerebras-lab/experiments/007_official_bicgstab_f32/RESULTS.md).

### 3.3 CG versus BiCGStab on matched SPD problems

The official BiCGStab examples happened to use symmetric positive-definite matrices, so we constructed matched CG/BiCGStab comparisons. The first two-case experiment, `008_cg_vs_bicgstab_spd`, compared the 5×5 and 4×6 problems. CG needed nine iterations versus BiCGStab's six but used 23.342% and 23.369% fewer cycles. Its work ledger was 10 SpMVs and 19 reductions versus BiCGStab's 13 SpMVs and 31 reductions.

Experiment 009 then held the 4×6 PE grid fixed and swept the local z length. CG again needed more iterations, but each CG iteration did much less work.

| Local z | N | Iterations CG/BiCGStab | Cycles CG/BiCGStab | CG cycle saving |
|---:|---:|---:|---:|---:|
| 4 | 96 | 9 / 6 | 47,561 / 61,970 | 23.2516% |
| 8 | 192 | 9 / 6 | 59,180 / 77,222 | 23.3638% |
| 16 | 384 | 10 / 6 | 90,811 / 107,723 | 15.6995% |
| 32 | 768 | 10 / 6 | 141,961 / 168,726 | 15.8630% |

The work ledger explained the apparently paradoxical result. At nine CG iterations, CG used 10 SpMVs, 19 solver-region reductions, and 27 vector passes. Six BiCGStab iterations used 13 SpMVs, 31 reductions, and 36 vector passes. The result was limited to one deterministic SPD stencil family on a fixed 4×6 grid, but it taught us to compare complete schedules rather than iteration counts alone.

Sources:

- [`cerebras-lab/experiments/008_cg_vs_bicgstab_spd`](cerebras-lab/experiments/008_cg_vs_bicgstab_spd)
- [`cerebras-lab/experiments/009_cg_bicgstab_spd_scaling/SCALING_RESULTS.md`](cerebras-lab/experiments/009_cg_bicgstab_spd_scaling/SCALING_RESULTS.md)

### 3.4 `collectives_2d` versus SDK allreduce

We next replaced the SDK allreduce integration with a composed `collectives_2d` implementation while holding the numerical work fixed. All eight runs passed. Both backends performed 31 timed reductions, 13 SpMVs, and 36 iterative vector passes.

| z | SDK cycles | `collectives_2d` cycles | `collectives_2d` overhead |
|---:|---:|---:|---:|
| 4 | 63,775 | 105,511 | 65.4% |
| 8 | 79,122 | 120,759 | 52.6% |
| 16 | 109,839 | 151,268 | 37.7% |
| 32 | 171,257 | 212,259 | 23.9% |

The absolute gap stayed near 41,000 cycles while the percentage gap shrank as more local work was added. Again, the important lesson was that a structurally sensible collective can lose once its complete task/message schedule is integrated.

Source: [`cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md`](cerebras-lab/experiments/010_bicgstab_collectives_2d/RESULTS.md).

### 3.5 What existed when chemistry exploration began

At the first chemistry audit, there was no Lennard-Jones, Coulomb, neighbor-list, Verlet, reaction, electronic-structure, or end-to-end chemistry CSL kernel in the tree. What existed was reusable infrastructure:

- f32 local arithmetic and transfers;
- empirical local-memory information;
- explicit routing and visualization;
- stencil SpMV;
- full-rectangle reductions;
- CG and BiCGStab;
- host/device numerical validation;
- device timestamps and simulator traces.

That distinction mattered. The chemistry project would have to build an application and scientific validation layer, not simply rename an existing kernel.

---

## 4. The first chemistry experiment map

The initial practical shortlist was deliberately modest:

1. Lennard-Jones pair energy/force.
2. Grid electrostatics/Poisson using the existing stencil and solver.
3. Mini Lennard-Jones molecular dynamics with periodic boundaries and resident timesteps.
4. Reaction-diffusion.
5. Arrhenius kinetics ensembles.
6. Lattice-gas/Ising adsorption.
7. Toy Hückel/tight-binding.

The proposed first sequence was a one-PE LJ pair kernel, a manufactured-solution Poisson solve, and then mini MD. These would have been good learning exercises, but they did not yet define a high-novelty research program.

Even at this stage, the simulator boundary was explicit. Fabric Simulator could support numerical correctness, conservation laws, mapping feasibility, memory use, simulated cycles, and controlled algorithm comparisons. It could not establish physical WSE throughput, CPU/GPU speedup, energy efficiency, or full-wafer scaling.

---

## 5. The deeper research-selection exercise

The goal then changed from “find chemistry kernels” to “find three genuinely strong WSE-3/chemistry research ideas.” We treated this as a selection problem, not open-ended brainstorming.

### 5.1 Novelty boundary

The literature audit showed that a straightforward short-range molecular-dynamics port would be weak. Perez and collaborators had already demonstrated WSE molecular dynamics with an Embedded Atom Method potential, reaching very high reported physical-hardware step rates for a metallic system. Generic stencils, FFTs, Ising-style Monte Carlo, and particle-transport Monte Carlo also had existing WSE precedents.

This eliminated several tempting but crowded directions:

- another LJ or EAM demonstration;
- a generic PME/Ewald port, which was too close to existing wafer-scale FFT capability;
- “put a machine-learned potential on WSE” without a sharper algorithmic claim;
- a generic reaction-diffusion or Poisson port as the flagship result.

The strongest architectural pattern was instead:

> Turn a chemistry bottleneck into persistent local state plus mesh-native communication, then make the scientific and numerical structure part of the schedule.

### 5.2 Idea 1: WaferQEq

The charge-equilibration problem is

\[
\min_q \left(\chi^Tq + \frac{1}{2}q^THq\right)
\quad\text{subject to}\quad \mathbf{1}^Tq=Q.
\]

The charge constraint leads to two related linear systems with the same Hessian. Depending on sign convention, one solves for an electronegativity response and a constant-vector response, then combines them with a scalar Lagrange multiplier to reconstruct the charge-conserving solution.

The proposed WSE-specific design combined:

- fused traversal of the same QEq operator for two right-hand sides;
- independent per-RHS convergence masks;
- spatial atom-to-PE mapping;
- global charge-constraint scalars fused into collectives;
- persistent auxiliary solutions across MD frames;
- previous-frame and inertial predictors;
- residual replacement and fresh residual checks for f32 reliability;
- chemistry-aware diagonal/local preconditioning;
- an eventual matrix-free sparse interaction.

The novelty was never “CG on WSE” or “warm-start QEq.” QEq warm starts and extended-Lagrangian predictors already exist. The proposed contribution was the combined wafer-scale system: two-RHS reuse, trajectory coherence, charge conservation, sparse spatial mapping, and topology-aware communication.

Relevant prior work established that QEq needs two systems and can benefit strongly from trajectory-derived guesses, and that QEq is becoming a bottleneck in fourth-generation charge-aware machine-learned potentials:

- [Leven and Head-Gordon, inertial extended-Lagrangian QEq](https://arxiv.org/abs/1905.10872)
- [Gubler et al., particle-mesh QEq for fourth-generation potentials](https://arxiv.org/abs/2403.02155)
- [Iterative charge equilibration for fourth-generation neural-network potentials](https://arxiv.org/abs/2502.07907)

### 5.3 Idea 2: Wafer-Maxwell

Wafer-Maxwell proposed replacing the global PME/FFT phase with a local auxiliary electric field satisfying Gauss's law. The PE mesh would hold an x-y field decomposition with local z pencils, and nearest-neighbor updates would evolve the field while particles deposited charge-conserving currents.

The proposed experiments included field-pulse dispersion, static-charge potential, two-charge forces, boundary-crossing Gauss-law error, energy conservation, dielectric interfaces, and comparison against FFT Poisson. The high-value use cases were heterogeneous electrochemical interfaces, ionic transport, membranes, nanopores, and spatially varying dielectric media.

Its potential upside was larger than WaferQEq, but so was its physical/numerical risk: excessive field subcycling, f32 divergence or energy drift, grid anisotropy, self-force, and particle-migration costs could erase the architectural benefit.

Background:

- [Maggs and Rossetto, local simulation algorithms for Coulomb interaction](https://arxiv.org/abs/cond-mat/0111009)
- [Rottler and Maggs, local molecular dynamics with Coulombic interaction](https://arxiv.org/abs/cond-mat/0312438)
- [Wafer-scale FFTs](https://arxiv.org/abs/2209.15040)

### 5.4 Idea 3: WaferWE

WaferWE proposed placing a stochastic chemical trajectory or small bundle on each PE and performing weighted-ensemble resampling on wafer:

- progress-coordinate binning;
- hierarchical weight reduction;
- unbiased splitting and merging;
- mesh-aware state cloning;
- tiny-weight representation;
- rare-event flux and mean-first-passage-time accumulation;
- coupled parameter-perturbation trajectories for low-variance sensitivities.

The minimal scientific ladder was Schlögl bistability, a genetic toggle switch, a medium biochemical/catalytic network, and eventually battery-degradation or catalyst-poisoning microkinetics. Its key novelty requirement was a fully device-resident, statistically exact resampler rather than merely many independent simulations.

Background:

- [Weighted-ensemble simulation of chemical kinetics networks](https://arxiv.org/abs/1303.5986)
- [WSE Monte Carlo particle transport](https://arxiv.org/abs/2311.01739)

### 5.5 Why WaferQEq was selected

WaferQEq ranked first because it had:

- a recognized chemistry bottleneck;
- a crisp two-RHS algebraic structure;
- direct reuse of CG/BiCGStab, reductions, routing, and validation work;
- strong simulator-first falsification experiments;
- a plausible path from small dense tests to sparse atom-per-PE execution;
- relevance to both ReaxFF and charge-aware learned potentials.

Wafer-Maxwell remained the high-upside second program, and WaferWE the independent stochastic hedge. Only WaferQEq was started.

---

## 6. Creating the WaferQEq repository and numerical contract

A separate local Git repository, `wafer-qeq`, was created beside `cerebras-lab`. It was designed to be self-contained because the SDK container can hide sibling directories.

The initial repository included:

- an independent FP64 dense KKT oracle;
- a direct dual-RHS cross-check;
- a fused two-RHS Jacobi-PCG implementation with independent active masks;
- explicit fresh `b-Ax` convergence verification and residual replacement;
- QEq-shaped trajectory generation;
- conditioning stress cases;
- numerical and simulator claim contracts;
- experiment scaffolding;
- tests and CI configuration.

An important terminology correction was made early: the solver is a **fused two-RHS PCG**, not block-CG. The two right-hand sides share matrix traversal and scheduling, but the recurrences and stopping states remain separately defined.

The initial repository had no Git identity, remote, license, or commit. Those custody decisions were deferred rather than invented.

---

## 7. WaferQEq experiment ledger

### 7.1 Experiment 000 — CPU oracle and numerical foundation

**Status:** completed locally.

The oracle experiment established algebraic correctness before any CSL optimization. It compared the dense KKT solution, direct dual-system reconstruction, and fused PCG. It added invariance tests, asymmetric-RHS behavior, input validation, reliable residual checks, and failure classification.

Key result on a generated 32-atom, eight-frame trajectory:

| Start policy | Synchronized PCG iterations |
|---|---:|
| Cold | 72 |
| Previous-frame warm start | 37 |

The warm/cold iteration ratio was about `0.514`. Maximum charge error versus the independent FP64 KKT oracle was `7.325e-12`, and the reported KKT error was approximately `4.396e-13`.

The condition-number stress test was also useful. Cases near `10^2` and `10^4` converged under the FP64 test budget, while the deliberately difficult `10^6` case did not converge within 1,000 iterations using basic Jacobi preconditioning. This established preconditioning and finite-precision residual management as real research questions.

Source: [`wafer-qeq/experiments/000_cpu_oracle/RESULTS.md`](wafer-qeq/experiments/000_cpu_oracle/RESULTS.md).

### 7.2 Experiment 001 — single-PE f32 fused dual-RHS PCG

**Status:** simulator-completed.

This was the first go/no-go CSL experiment. It stored both right-hand sides together on one PE, executed f32 PCG, maintained independent masks, recomputed fresh residuals, withheld charge reconstruction on failure, and compared the f32-rounded device problem with the FP64 oracle.

The implementation was interrupted once during a patch. The ABI had gained absolute tolerance and extra diagnostics while the host launcher still used the old signature. The mismatch was detected and repaired before execution. Additional review caught two numerical traps:

- NaNs could otherwise masquerade as convergence.
- Convergence reached on the final allowed iteration could otherwise be misclassified.

The remote Ubuntu run also exposed two portability/orchestration issues before science execution:

- Ubuntu had `python3`, not `python`.
- `cs_python` mounted the current working directory, so launching from the experiment subdirectory hid the `src/waferqeq` package.

Both were repaired without changing the numerical experiment.

The eight-case sweep produced:

| Case | Result | Timed cycles |
|---|---|---:|
| N=2 | Converged, charge error `4.64e-8` | 4,888 |
| N=4 | Converged | 7,078 |
| N=8 independent-mask | Converged; RHS stops `0,1` | 14,485 |
| N=8 fixed | Converged | 27,087 |
| N=16 | Converged | 116,091 |
| N=32 | Converged | 373,167 |
| κ≈100 | Converged in 48/55 iterations | 1,016,399 |
| κ≈10,000 | Expected max-iteration/stagnation boundary at 1,024/1,024; no reconstruction | 18,730,142 |

Seven cases satisfied the required convergence gates. The κ≈10,000 case produced exactly the predeclared finite max-iteration outcome, with no hidden non-finite or curvature breakdown. It took roughly ten minutes of host wall time, demonstrating why expensive stress cases should be separated from routine CI.

Source: [`wafer-qeq/experiments/001_single_pe_dual_rhs/RESULTS.md`](wafer-qeq/experiments/001_single_pe_dual_rhs/RESULTS.md).

### 7.3 Experiment 002 — rectangle-wide fused reductions

**Status:** design-only as an independent milestone.

This experiment was reserved for distributing the two-RHS reduction structure over a PE rectangle and comparing independent and fused reductions. Its concepts were later exercised inside Experiment 006, but there is no standalone completed Experiment 002 result that should be cited as an executed scientific outcome.

### 7.4 Experiment 003 — matrix-free QEq

**Status:** design-only.

This experiment was intended to compare dense, explicit sparse, and matrix-free QEq operators and independent versus fused RHS traversal. The later CHO105 work implemented an exact sparse fixed-union operator, but a complete chemistry-general matrix-free interaction was not finished here.

### 7.5 Experiment 004 — generated trajectory coherence

**Status:** simulator-completed and independently replicated.

We generated a 32-atom, 16-frame QEq-like trajectory and froze three start policies:

- cold zero state;
- previous-frame state;
- linear extrapolation `2x[t-1]-x[t-2]`.

Frame 0 was cold for every arm. Each arm advanced only from its own prior device results. Predictor/reset work was measured on PE, and all results were checked against the exact solution of the f32-rounded problem.

Steady-frame result:

| Start policy | Synchronized iterations | PE cycles | Relative speedup |
|---|---:|---:|---:|
| Cold | 60 | 5,669,235 | 1.00× |
| Previous frame | 2 | 2,185,964 | 2.59× |
| Linear extrapolation | 12 | 3,067,672 | 1.85× |

Thirteen of 15 steady previous-frame solves required zero PCG iterations. All 96 solves over two complete simulator executions passed residual, charge-conservation, KKT, status, and finiteness gates. The two executions were byte-identical.

This result showed strong temporal coherence, but it also showed that a seemingly more sophisticated predictor can be worse than simply retaining the previous solution.

Source: [`wafer-qeq/experiments/004_trajectory_coherence/RESULTS.md`](wafer-qeq/experiments/004_trajectory_coherence/RESULTS.md).

### 7.6 Experiment 005 — real C5H12 ReaxFF trajectory

**Status:** simulator-completed and independently replicated.

The generated fixture was not sufficient for a chemistry claim, so a 17-atom C5H12 trajectory was generated with LAMMPS/ReaxFF. The LAMMPS source was pinned at commit `c4fe7a5...`, and the QEq operator/charges were independently reconstructed.

Sixteen consecutive frames were retained. LAMMPS charges agreed with the independent dense FP64 KKT solution to approximately `4.36e-14 e`, a very strong source/oracle check.

Steady-frame result:

| Start policy | Iterations | Simulated on-PE cycles | Relative speedup |
|---|---:|---:|---:|
| Cold | 340 | 7,499,771 | 1.00× |
| Previous frame | 171 | 4,134,454 | 1.81× |
| Linear extrapolation | 108 | 2,916,099 | 2.57× |

All 48 solves passed residual, charge conservation, KKT, and finite-output gates; the worst device-versus-LAMMPS charge error was approximately `5.89e-5`. Two chemistry generations produced identical arrays, and two simulator runs produced byte-identical numerical results.

This real trajectory reversed the ordering from Experiment 004: linear extrapolation beat previous-frame retention. The correct conclusion was therefore not “predictor X always wins,” but that predictor value depends on trajectory dynamics, tolerance, and residual-to-threshold behavior. This motivated an adaptive residual-probed predictor rather than a fixed universal policy.

The limitations were explicit: one small molecule, one temperature/timestep, 16 frames spanning only 3.75 fs, one PE, no reaction, no native LAMMPS auxiliary-state comparison, and no hardware measurement.

Sources:

- [`wafer-qeq/experiments/005_reaxff_trajectory/RESULTS.md`](wafer-qeq/experiments/005_reaxff_trajectory/RESULTS.md)
- [`wafer-qeq/docs/chemistry-snapshot-v1.md`](wafer-qeq/docs/chemistry-snapshot-v1.md)

### 7.7 Experiment 006 — exact sparse CHO105 on 105 PEs

**Status:** major simulator-completed milestone with several subexperiments; one later multicast branch remains unaccepted.

#### Chemistry and mapping

The system contained 105 atoms: H60/C25/O20. One atom and one sparse Hessian row were mapped to each PE. The baseline rectangle was 15×7. Across the 16-frame trajectory, the fixed union/intersection contained 2,074/2,061 off-diagonal entries; frame 0 contained 2,067; maximum union degree was 66.

The operator used a fixed-union ELL-like representation and normalized the imported sign convention from `H t = -1` to the internal `H t = +1` form.

#### M0 — exact sparse dual SpMV

M0 performed packed dual-vector replication, fused sparse row products, and a checksum reduction.

| Metric | Result |
|---|---:|
| PE mapping | 15×7 = 105 PEs |
| Timestamped cycles | 9,864 |
| Device-versus-ordered-host SpMV error | 0.0 |
| Global checksum | `[-635.89501953125, 105.0]` |
| Replications | 2 |

The scientific result and timed region were identical in both executions. Differences in simulator log invocation identifiers and post-kernel idle shutdown were outside the measured region.

#### M1 — full distributed frame-zero QEq solve

M1 integrated distributed Jacobi-PCG with independent RHS masks, shared sparse traversal, residual refresh, fail-closed statuses, and constrained-charge reconstruction.

| Metric | Result |
|---|---:|
| Synchronized updates | 43 |
| RHS stop updates | 41 / 43 |
| Residual refreshes | 6 / 7 |
| Timestamped cycles | 1,185,126 |
| Max charge error vs f32-rounded KKT | `7.6741e-5 e` |
| Neutrality error | `1.4194e-6 e` |
| Scaled KKT backward error | `3.8729e-6` |

The result was deterministically replicated twice.

#### M2 — full 16-frame replay

Host sizing showed that frame-zero `rtol=1e-5` was not uniformly safe over the trajectory. The frozen replay therefore used `rtol=2e-6`, for which all 64 host arm/frame sizing solves passed.

The loaded WSE program replayed frames 0–15 using a host-computed linear predictor.

| Metric | Result |
|---|---:|
| Synchronized updates across frames | 331 |
| Per-RHS updates | 330 / 313 |
| Residual refreshes | 60 / 50 |
| Sum of timestamped regions | 9,548,166 cycles |
| Replications | 2, identical scientific/auxiliary hashes |

This established trajectory correctness for one chemistry system, not a full trajectory-performance comparison.

#### M3 Gate A — exact exchange-only route versus allreduce

The first communication hypothesis was that an exact 2-D exchange that moved only needed payloads would beat a zero-filled allreduce.

| Arm | Modeled payload word-hops | Timestamped cycles |
|---|---:|---:|
| SDK allreduce control | 242,340 | 5,894 |
| Exact 2-D route | 21,840 | 6,888 |

The exact route reduced modeled payload traffic by about 90.99% but was 994 cycles slower. This was the first clear negative result showing that payload count alone was not a latency model.

An equal-payload Hamiltonian snake then held logical payload word-hops at 21,840 but took 25,455 cycles, or 3.696× the exact 2-D route. That isolated schedule shape as important, while still acknowledging that route depth, message granularity, task activation, and dynamic owner mapping changed together.

#### M3 Gate B — one PCG update

The exact route replaced only the iterative `gather_p` in a matched dual-path binary.

| Metric | Control | Exact | Difference |
|---|---:|---:|---:|
| Full one-update region | 46,632 | 47,617 | +985 cycles, +2.112% |
| `gather_p` envelope | 5,935 | 6,909 | +974 cycles |
| Modeled word-hops | 512,376 | 291,876 | -43.0348% |

Every compared f32/u32 slot was bitwise validated in two matched pairs/four fresh simulator invocations.

#### M3 Gate C — complete frame-zero solve

The exact route replaced all 43 active iterative `gather_p` calls while leaving the nine `gather_x` collectives unchanged. This avoided claiming traffic reduction for collectives that were not replaced.

| Metric | Control | Exact | Difference |
|---|---:|---:|---:|
| Full solve | 1,196,301 | 1,237,495 | +41,194 cycles, +3.443% |
| Sum of `gather_p` envelopes | 255,162 | 295,883 | +40,721 cycles |
| Modeled word-hops | 13,343,702 | 3,862,202 | -71.056% |

The remaining +473 cycles occurred outside the gather envelopes. Both counterbalanced pairs were bitwise identical over the compared scientific state and all 43 `p`/`Ap` traces. Chemistry, residual, neutrality, KKT, energy, dipole, signed-zero, source, SDK, compiled-tree, and artifact gates passed.

The compact result bundle had root SHA-256 `c21d872e7fd5850debf308f3a9e99c80c90ffac52120009851c17d2eaa00093d`. The separately preserved 126-file compiled tree had digest `b55851c8...`. The post-freeze repository validation reported 130 passed and one expected Windows symlink skip.

This is the project's clearest systems result:

> A 71.056% modeled traffic reduction made the complete simulated solve 3.443% slower because implemented scheduling and completion overhead dominated.

#### M3 Gate D — co-packing the two RHS transfers

Gate D compared three paths:

- allreduce control;
- split exact transfer;
- batched exact transfer of both RHSs.

Three Latin-order blocks produced nine fresh simulator invocations.

| Metric | Split exact | Batched exact | Batched improvement |
|---|---:|---:|---:|
| Sum of 43 gather envelopes | 316,480 | 264,837 | -51,643, -16.317935% |
| Full solve | 1,258,006 | 1,204,084 | -53,922, -4.286307% |

Split and batched arms had exactly the same modeled word-hops, so this was a fixed-traffic scheduling/DSD-transfer experiment. Batching recovered most of the split-control deficit but remained slower than the control by 9,675 gather cycles and 7,869 full-solve cycles.

#### M3 Gate E-A — reciprocal geometry campaign

The batching hypothesis was then tested across six 105-PE factor rectangles:

- 3×35 and 35×3;
- 5×21 and 21×5;
- 7×15 and 15×7.

The final campaign required:

- compile/resource audits for all six layouts;
- 18 timer-free control/split/batched qualification invocations;
- 54 retained timed invocations;
- within-geometry bitwise scientific parity;
- independent chemistry checks;
- deterministic timing and full provenance verification.

The preregistered endpoint was the worst per-gather batching effect across geometries. It passed:

`D_worst = -335 cycles/gather` at 35×3.

Thus batching beat split exact transfer in all six layouts. Tall rectangles showed larger descriptive batching benefits than their reciprocal wide rectangles. However, batched exact transfer remained slower than the SDK control in every layout.

| Rectangle | Batched vs split, gather | Batched vs split, full solve | Batched minus control, full solve |
|---:|---:|---:|---:|
| 3×35 | -37.231% | -16.374% | +125,766 cycles |
| 35×3 | -3.205% | -0.947% | +2,550 |
| 5×21 | -34.813% | -12.597% | +66,351 |
| 21×5 | -9.379% | -2.528% | +1,326 |
| 7×15 | -31.778% | -9.968% | +38,097 |
| 15×7 | -16.318% | -4.359% | +9,150 |

The campaign required four source/protocol generations before the final retained result:

1. **Campaign v1 rejected:** the host oracle assumed the wrong reduction association; SDK allreduce begins with a final-PE accumulator. Amendment 1 corrected the oracle.
2. **Campaign v2 rejected:** an inactive RHS device lane was zero while the host retained its residual. Amendment 2 aligned inactive-lane semantics.
3. **Campaign v3 rejected:** the device refreshed the residual vector while the host retained a stale scalar. Amendment 3 corrected the host recurrence state.
4. **Campaign v4 passed:** all qualification and retained runs succeeded.

After the runs, the final combiner stopped on two deterministic provenance expectations: compiler parameters were decimal strings in `out.json`, not integers, and the recorded layout path differed from the expected form. A post-run validator correction fixed only those expectations. It did not change or rerun raw captures, timings, scientific arrays, compiler output, per-geometry results, the hypothesis, or support rule.

Canonical final archive size: 30,082,067 bytes.  
Canonical final archive SHA-256: `d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f`.

Sources:

- [`wafer-qeq/experiments/006_cho105_sparse_wse/STATUS.md`](wafer-qeq/experiments/006_cho105_sparse_wse/STATUS.md)
- [`wafer-qeq/experiments/006_cho105_sparse_wse/M3_PCG_FULL_SOLVE_RESULT.md`](wafer-qeq/experiments/006_cho105_sparse_wse/M3_PCG_FULL_SOLVE_RESULT.md)
- [`wafer-qeq/experiments/006_cho105_sparse_wse/M3_DUAL_RHS_BATCHING_RESULT.md`](wafer-qeq/experiments/006_cho105_sparse_wse/M3_DUAL_RHS_BATCHING_RESULT.md)
- [`wafer-qeq/experiments/006_cho105_sparse_wse/M3_GEOMETRY_BATCHING_RESULT.md`](wafer-qeq/experiments/006_cho105_sparse_wse/M3_GEOMETRY_BATCHING_RESULT.md)

#### M4 — sparse multicast

**Status:** source candidate, not accepted.

M4 attempted a more selective sparse multicast. Version 1 was rejected before compilation because endpoint receive counts were inconsistent, creating a deadlock-class risk, and because packing and pruning decisions were mixed. Version 2 separated the concerns and remains a source candidate awaiting a valid compilation/qualification path. There is no M4 timing result.

### 7.8 Experiment 007 — physical WSE-3 validation

**Status:** access and protocol design only; physical execution is 0% complete.

The draft physical validation protocol proposed:

- multiple chemistry families rather than CHO105 alone;
- system sizes from roughly 1K toward 256K atoms where feasible;
- control, exact, graph-selective, and hybrid communication arms;
- repeated hardware sessions and calibration/variance gates;
- explicit P0–P5 advancement stages;
- CPU/GPU baselines only under matched definitions.

Potential access routes researched included Argonne ALCF discretionary access, EPCC/EIDF, Pittsburgh/ACCESS routes requiring an appropriate PI, and direct Cerebras research outreach. No physical WSE allocation or run has occurred. Hardware outreach should begin once the target compiler/runtime path and a broader simulator packet are ready; it is not necessary to wait for a finished paper, but it is premature to request expensive hardware time with only the current one-family fixed-size campaign.

Source: [`wafer-qeq/experiments/007_wse3_hardware_validation`](wafer-qeq/experiments/007_wse3_hardware_validation).

### 7.9 Experiments 008–014 — schedule compiler and exact scheduler studies

The negative communication results redirected part of the work from chemistry kernels to schedule generation and attribution.

#### Experiment 008 — WSE schedule IR

**Status:** source-complete as an abstract compiler foundation, not proven image legality.

An abstract WSE schedule IR/compiler was created. The CHO105 importer reconstructed 105 terminal sets/trees, 14 horizontal epochs, and six vertical epochs, and reproduced 11 legacy arrays. This established deterministic translation into an abstract schedule representation. It did not establish that generated images were accepted or executable by the real CSL toolchain.

#### Experiment 009 — exact tiny schedule oracle

**Status:** completed for the abstract model.

An exact oracle for at most eight PEs/eight values used exhaustive enumeration plus an independent SciPy/HiGHS MILP. On the M4 fixed-tree profile it found a 19-epoch schedule versus the prior 20-epoch schedule, with 1,406 batches rather than 2,017 and 6,288 events. The MILP contained about 160,541 variables and 306,373 rows. The 19-epoch result was optimal only under the stated abstract fixed-tree model, not a physical WSE claim.

#### Experiment 010 — exact corpus v2

**Status:** completed for the abstract model.

The deterministic corpus contained 65 tiny cases:

- 50 feasible cases with exact oracle/MILP agreement;
- 11 infeasible cases;
- four explicit capacity aborts;
- zero mismatches.

#### Experiment 011

No experiment was assigned this number. The gap is historical and should not be interpreted as missing evidence.

#### Experiment 012 — frontier scheduler A1

**Status:** completed as a heuristic study.

A1 matched the minimum epoch count on all 50 feasible exact-corpus cases and produced 19 epochs for M4, but used 2,084 batches. Adversarial examples showed epoch gaps of 4 versus 3 and packing gaps of 3 versus 2. It was therefore useful but not globally optimal.

#### Experiment 013 — bounded portfolio A1.1

**Status:** completed as a heuristic study.

A bounded portfolio retained the 19 M4 epochs while reducing batches to 962. Lower bounds were 420 globally and 590 under a directed-link restriction, so 962 was an improvement, not a proof of batch optimality.

#### Experiment 014 — A1.2 work counters

**Status:** diagnosis-only.

Instrumentation exposed quadratic work growth and failed a conformance target. This phase diagnosed the scaling path but did not complete the proposed remediation.

#### Experiment 015

No experiment was assigned this number.

### 7.10 Experiment 016 — generic CSL backend and evidence ladder

**Status:** active; generic syntax compatibility established, target compile not yet qualified.

The abstract schedule work was not enough for a WSE paper. We needed a path from an abstract image to real CSL accepted by the SDK. Experiment 016 therefore created a deliberately tiny causal backend target:

- a 3×1 PE line;
- two u32 values;
- explicit transit and terminal behavior;
- poison values to detect unintended writes;
- barriers and completion/status records;
- a structural verifier and host replay;
- a descriptor/interpreter and compile auditor;
- runtime launch paths hard-disabled until lower gates passed.

The target is not chemistry by itself. It is the smallest controlled backend proving ground for the schedule/compiler path that future WaferQEq communication programs would use.

The very extensive G0/G1/D0 ladder was built because compiler observations were being treated as one-shot evidence. Every stage had to distinguish source qualification, Linux portability, generic syntax compatibility, target compilation, runtime execution, and scientific authority.

### 7.11 Experiment 017 — critical-pair and causal scheduling development

**Status:** extensive source/design work; no qualifying runtime campaign.

Experiment 017 searched for small schedule motifs where alternative routing/packing decisions caused controlled changes.

- **v1 rejected before construction:** impossible background rows and balance failures.
- **v2 generated 672 plans but was rejected:** 73 defective bases and transpose ambiguity exposed inconsistent construction semantics.
- **v3 remained prospective/source-only:** it was not activated as a qualifying campaign.

A strict 3×3 pair with distinct sources and a common consumer was solved under several objective combinations. At capacity `2p`, objective tuples differed; at capacity `p`, all five relevant batches were forced and the A2 benefit disappeared. A scalable square family over small `m,p` values produced 48 independently checked cells, but additional congestion candidates appeared for larger production cases, limiting the theorem. An anisotropic `(a,b,c)` family created 112 parents, 36 core cases, and 1,792 abstract cells. These remain abstract/source-level scheduling evidence, not chemistry, runtime, or hardware results.

---

## 8. Repository ownership, privacy, licensing, and custody

### 8.1 Decisions eventually frozen

The repository-administration questions were resolved as follows:

- **Author/owner:** Eyüp Başaran
- **GitHub username:** `eyupbasaran`
- **Git email:** `ebasaran21@ku.edu.tr`
- **Remote:** `https://github.com/eyupbasaran/wafer-qeq.git`
- **Visibility:** private during research development
- **License:** Apache-2.0 for reviewed original code
- **Protocol policy:** freeze protocols before one-shot experiments; preserve failures; do not overwrite or silently retry

The license does not automatically relicense LAMMPS-derived inputs, third-party Cerebras SDK sources, or chemistry evidence. Those remain in separate provenance/licensing boundaries.

### 8.2 Why the Git history looks unusual

Most early numerical and simulator work existed in a large local untracked tree. The first curated private repository commit was not created until 28 July 2026. The `main` branch therefore contains repository metadata and reviewed source closure rather than every raw early artifact.

This means two things are simultaneously true:

1. The local `wafer-qeq` working tree contains the broad scientific history and retained artifacts.
2. The curated private Git branches contain only the source/evidence closures that were reviewed and frozen for each gate.

The untracked files are not necessarily disposable. Many are the original scientific work. They should be classified and imported deliberately, not mass-added or deleted.

### 8.3 Major custody commits

| Date | Commit | Purpose |
|---|---|---|
| 2026-07-28 | `bad15bb` | Private repository metadata on `main` |
| 2026-07-28 | `9fc03b1` | G0 source baseline v1 |
| 2026-07-28 | `5f48575` | Repair self-containment |
| 2026-07-28 | `a29d946` | G0 v2 and retained Python alignment |
| 2026-07-28 | `4078f8d`, `4b21fef`, `9957a4c` | G1-S v1 source qualification |
| 2026-07-29 | `07d5e79`, `a70f750`, `05759db`, `cc2b472` | G1-S v2 portability repairs |
| 2026-07-29 | `63111c3`, `69e5b11`, `103a842`, `f7df0f8`, `53e52a7`, `75f7c64` | G1-S v3 hosted/reproducible repairs and final source gate |
| 2026-07-29 | `6690c15` | G1-S v4 and G1-L host/toolchain qualification source |
| 2026-07-29 | `7d7831b`, `2150989`, `1e5e9ef` | D0 v1–v3 compiler-observation source |
| 2026-07-30 | `1508dfc` | D0R1 compatibility source |
| 2026-07-30–08-01 | `5c67953`, `a3c6733`, `552d4bc`, `3984728`, `ac148e9`, `c113195`, `8dcfdf0` | D0R2 repairs and v2 source |
| 2026-08-01 | `8e870e1` | D0R3 generic compatibility recovery source |
| 2026-08-02 | `632cdd6` | D0R3 compatibility evidence |
| 2026-08-02 | `97c23ab` | D0R4 target source v1 |
| 2026-08-02 | `6505b9e` | D0R4 target source v2 |
| 2026-08-02 | `3fe3cf7` | D0R4 failure-closure repair |
| 2026-08-02 | `5225f6a` | D0R4 failure-recovery evidence custody |

### 8.4 Selected authenticated transfer bundles

Several repair/evidence stages were moved to the Ubuntu host as named Git bundles. The upload approvals bound the filename, destination, byte count, and SHA-256 before extraction. Important retained transfers included:

| Bundle | Size | SHA-256 | Purpose |
|---|---:|---|---|
| `wafer-qeq-g1-v3-repair-f1040be.bundle` | 2,004,095 | `a4d2b6d8fe4bc69e2f1789865778582b94731841166fff87e8d4a51e73eaaaca` | G1 v3 Linux/host repair source |
| `wafer-qeq-d0r4-target-source-v1-97c23abc.bundle` | 2,948,429 | `d4525a4dbd3c9961236d884ef014cfb4f430b3308136e862ae51f31912b8dfe3` | D0R4 v1 target-source qualification |
| `wafer-qeq-d0r4-target-source-v2-6505b9e3.bundle` | 3,151,753 | `44eeaae331e86d991afdfbe2cf77b8ed2e108fb167708c9c650a168b84ce4b6c` | D0R4 v2 target-source qualification |
| `wafer-qeq-d0r4-failure-closure-repair-v1-3fe3cf73.bundle` | 3,189,769 | `a1b6679dd0208e916900659c29024a07ff55256c2e0cccde2ed2677f1f732d46` | Compiler-free failure-recovery qualification |
| `wafer-qeq-d0r4-v2-failure-recovery-evidence-v1-5225f6a0.bundle` | 3,255,031 | `20e00e592a3cead7502aefbaea324bc9fa03ba77a13a6a33e426e5d5cef0b52f` | Final D0R4 failure-recovery evidence |

Earlier Gate E-A source, preregistration, wrappers, tests, and documentation were also explicitly authorized for upload to `/home/ubuntu/wafer-qeq`. When direct transfer was unavailable, the user pasted the disclosed extraction commands; later transfers used the working SSH path. No transfer authorization was treated as authority to invoke a compiler or simulator unless a separate one-shot approval explicitly covered that invocation.

---

## 9. G0/G1/D0 compiler and reproducibility ladder

This section records the source/compiler qualification work because it explains both the current blocker and why an apparent “Compilation successful” message did not become an accepted target result.

### 9.1 G0 — curate the scientific/source closure

G0 identified the functional union needed for the research code rather than freezing the entire dirty tree. The scientific functional union contained approximately 85 files: 66 causal-runner files, 14 Phase 3 files, and five portfolio files, with support closure handled separately.

G0 v1 failed a fresh-clone review because lineage was missing, privacy assumptions were stale, and self-audit files were omitted. G0 v2 repaired the closure and bound the retained Python runtime.

### 9.2 G1-S — portable source qualification

G1-S progressively hardened source-only validation:

- canonical pytest collection;
- venv binding;
- Linux path/encoding portability;
- hosted process-limit portability;
- manifest file modes;
- failure-artifact closure;
- clone-reproducible control modes;
- source-test identity validation.

The final v3 source run retained 466/466 passing tests. It was then carried into v4/G1-L.

### 9.3 G1-L — Linux host and external toolchain identity

G1-L authenticated the SDK host/toolchain environment without invoking the compiler or runtime. It recorded nine probes and a 50 ms process monitor with 70 samples. No relevant process anomaly was found. All downstream authorities—compiler, runtime, simulator, WSE, chemistry, cycles, performance—remained false.

This stage proved host/toolchain identity and absence of competing processes; it did not prove CSL compatibility.

### 9.4 D0 v1 — hosted CI did not run

The first D0 attempt targeted hosted GitHub execution but failed because of account/billing/runner availability. No runner and no compiler were launched. The failure said nothing about CSL source.

### 9.5 D0 v2/v3 — first compiler observation

D0 v2/v3 repaired source and observation contracts. D0 v3 made one compiler call. The compiler exited 1, and the importer reported `unexpected-collector-error`. No runtime or simulator launched. This was retained as a negative compiler-observation result, not evidence that the target algorithm was wrong.

### 9.6 D0R1 — host-custody failure before the generic probe

D0R1 tried to compile an independent 1×1 generic compatibility control. It stopped because an SDK `__pycache__` directory had mode `0775`, which violated the rule against group/other-writable SDK entries. The version probe had succeeded, but the source compile did not establish compatibility. The attempt was consumed. This led to prospective host permission cleanup rather than retroactive reinterpretation.

### 9.7 D0R2 v1 — producer/consumer readiness-contract mismatch

D0R2 v1 stopped before claim creation and before any compiler/version child. The readiness producer emitted and hashed an 11-field shared-lock identity, but the runner revalidated a legacy seven-field projection. The missing fields were `ctime_ns`, `gid`, `mtime_ns`, and `size_bytes`.

Because the failure occurred before the irreversible claim, it was non-consuming, but the frozen tag was not moved or reused. A fresh v2 namespace was created.

### 9.8 D0R2 v2 — compiler exit zero, process monitor anomaly

D0R2 v2 created its claim and invoked the generic compile once. The compiler returned zero, but the process monitor did not recognize the actual in-container `sdk_debug_shell` exec path. The frozen result was `generic-toolchain-syntax-not-established` with reason `process-monitor-anomaly`.

The retained transcript showed a descendant PID transitioning through:

- `/usr/bin/env python /cbcore/bin/sdk_debug_shell compile ...`;
- the in-SIF Python interpreter running `/cbcore/bin/sdk_debug_shell compile ...`.

The monitor recognized only the host-path form. The attempt was consumed and not promoted.

### 9.9 D0R3 — generic syntax compatibility established

D0R3 changed only the exact process-lineage classifier. It accepted the authenticated transient `/usr/bin/env` state and required the exact in-SIF Python state with the frozen compile suffix. It remained fail-closed on incomplete sampling, wrong ancestry, unrecognized states, runtime mode, simulator processes, or unrelated relevant processes.

D0R3 succeeded and was sealed with offline and same-host verification. Its only positive claim was:

> One exact independent 1×1 CSL control was accepted by one exact recorded generic SDK 2.10/WSE-3 compile path.

It did not authorize the WaferQEq target compile, runtime, simulator, WSE, chemistry, cycles, or performance.

Evidence commit: `632cdd6`. The compact receipt was approximately 664 KB.

### 9.10 D0R4 v1 — target readiness-authority mismatch

D0R4 v1 introduced the actual 3×1 WaferQEq backend target package. It stopped before claim creation because the readiness record described compiler observation as advisory/false while the target plan expected it as true. No child process or compiler was invoked. The v1 namespace was not reused.

### 9.11 D0R4 v2 — target compiler accepted source, custody rejected output

D0R4 v2 repaired the readiness contract, froze the target at tag object `f38d09275ea9faabf38bad6df7d98d1f23a13b2c`, created the irreversible run-001 claim, and invoked the compiler exactly once.

The compiler returned exit status zero and emitted `Compilation successful`. However, the inherited host umask produced directories with mode `0775` and files with mode `0664`. The frozen output inventory rejected `out/out.json` as `file-writable-by-others`.

Because output custody was part of the predeclared success definition:

- the compiler invocation was consumed;
- no authenticated target compile was established;
- no F0 advancement was granted;
- no runtime/simulator/WSE execution occurred;
- the output tree was quarantined and treated as non-authoritative.

The frozen D0R4 verifier also lacked a terminal-state branch for “clean compiler exit followed by output-inventory permission failure.” Instead of editing the consumed verifier or replaying the compiler, a separate failure-only recovery verified and sealed the exact retained receipt, stdout, stderr, exit status, claim, quarantine inventory, and archive. Every downstream authority remained false.

Final failure-recovery evidence:

- commit `5225f6a0ca9e97c62104cd17799a370d97510987`;
- tree `5cc17a0d313efc7ab1f2a9d85475f6a62b79b1ff`;
- tag object `b8fff54bf3d3eb2c294027e18cca8d48aaebb322`;
- bundle `wafer-qeq-d0r4-v2-failure-recovery-evidence-v1-5225f6a0.bundle`;
- bundle size 3,255,031 bytes;
- bundle SHA-256 `20e00e592a3cead7502aefbaea324bc9fa03ba77a13a6a33e426e5d5cef0b52f`;
- regression qualification: 1,223 passed, 36 skipped;
- focused failure-recovery qualification: 115 passed.

### 9.12 D0R5 — current permission-custody repair

**Current status:** prospective source, uncommitted, compiler-free only.

D0R5 is a direct child worktree of the D0R4 failure-recovery evidence commit. It reuses the exact D0R4 v2 target package byte for byte:

- target tree SHA-256 `f758f8d86a15773488773787b7a47c84b69940f80b77970559a1b5fd1dfe569d`;
- `layout.csl` SHA-256 `09f64e3ea7b49199e23286f3c20d3fe59afdaa590430441850bf421108cebc32`;
- `pe.csl` SHA-256 `2459bbd673c39ba5baa71aa1a5ef33f643cc1935d1e3bd430a07423e45486662`;
- manifest SHA-256 `e7f9e9f6859d9fc6bb57793d70f8e825e7dff26b06bbddd8dd222746adea4050`.

The only intended causal change is permission custody:

- launcher establishes `umask 0077` immediately before repository `chdir`/`execve`;
- runner rejects any mismatched inherited mask before lock/readiness/claim activity;
- the compiler child receives `umask=0o077` explicitly;
- normal 0777/0666 creations become 0700/0600;
- output inventory continues to reject group/other writable products.

Current uncommitted additions include the D0R5 protocol, provenance plan, launcher, runner, verifier, closure builder, and focused tests. The last known plan was regenerated. A read-only validation run during preparation of this history produced:

- Ruff lint: passed;
- Ruff formatting check: eight files would be reformatted, two already formatted;
- focused D0R5 pytest set: 60 passed, 14 failed, 5 skipped.

The failures show that D0R5 is not ready to freeze. In the output-permission and output-race cases, the runner currently collapses the intended specific terminal reason into `terminal-assembly-failed`. Several neighboring mutation tests also show missing fail-closed verifier coverage, and the failure-only closure receives the generic terminal reason rather than `file-writable-by-others`. Some later test errors encounter null lock/compile fields because the upstream terminal receipt did not assemble in the intended detailed state. These are compiler-free contract defects; they do not change the exact target package and did not invoke a compiler.

The launcher must also be staged with Git mode `100755` before any source freeze.

Exact next gate:

1. Repair the D0R5 terminal receipt/verifier/closure contract so the 14 focused failures pass with their specific fail-closed reasons.
2. Format the eight D0R5 files.
3. Regenerate the plan and confirm byte equality.
4. Run focused and full compiler-free tests on Windows.
5. Stage the launcher with `git add --chmod=+x` and verify mode `100755`.
6. Commit, create the annotated source tag, build and hash the bundle.
7. Qualify the clean detached source on Ubuntu without invoking `cslc`.
8. Present the exact tag, hashes, transport, and compiler command.
9. Obtain a fresh explicit one-shot approval.
10. Create the fresh D0R5 `run-001` claim and invoke the compiler exactly once.
11. If and only if compilation and output custody pass, proceed to F0 output-schema audit and an untimed 3×1 line runtime gate.

Source: [`wafer-qeq-d0r5-target-v1/experiments/016_generic_csl_backend/D0R5_TARGET_COMPILE_RECOVERY_PROTOCOL_2026-08-02.md`](wafer-qeq-d0r5-target-v1/experiments/016_generic_csl_backend/D0R5_TARGET_COMPILE_RECOVERY_PROTOCOL_2026-08-02.md).

---

## 10. Remote machine and operational history

### 10.1 Machine

The simulator host was an Ubuntu 24.04 AWS EC2 instance with private hostname `ip-172-31-47-234` and private address `172.31.47.234`. The Cerebras SDK was installed under `/home/ubuntu/software/cerebras/sdk/cs_sdk`. The target compiler/runtime container was SDK 2.10.0 build `sdk-202604101435-4586d3f0d8`.

The SSH key name was `crbrs.pem`. No key contents were copied into research artifacts.

### 10.2 Public IP changes

Stopping and starting the non-Elastic-IP EC2 instance repeatedly changed its public address. Addresses used at different times included:

- `13.60.249.5`;
- `13.60.206.210`;
- `16.171.22.97`;
- `13.60.232.230`.

The changing IP caused several apparent “interrupted” sessions even when the local experiment state was intact.

### 10.3 SSH/network debugging

Early direct SSH attempts timed out before authentication. We explicitly selected `crbrs.pem` and disabled unrelated registered SSH identities, so the second local key was ruled out.

On the instance, `sshd` was verified listening on `0.0.0.0:22` and `[::]:22`. A 60-second `tcpdump` filtered for the local egress IP captured zero packets. This showed that the connection was being dropped before Ubuntu rather than rejected by the key or sshd.

We inspected:

- the route `0.0.0.0/0 -> Internet Gateway`;
- Network ACL inbound/outbound rules;
- security-group inbound SSH and outbound all traffic;
- the difference between AWS CloudShell and the actual EC2 instance terminal.

The AWS edit-screen “Save rules” button caused confusion: its presence did not mean the displayed rules were unsaved. That misreading led to an unnecessary request to save already-saved rules and was later acknowledged. Connectivity was eventually restored when the instance's current public IP was used.

### 10.4 File transfer

Because direct transfer was unreliable early on, some bundles were provided as local archives with exact filename, size, and SHA-256; the user pasted the extraction commands in the browser terminal. Later SCP/SSH transfers worked. Each sensitive one-shot bundle had a named destination and checksum, and extraction went to a fresh path rather than overwriting prior evidence.

### 10.5 Concurrent experiments on the same host

Another experiment sometimes ran on the same machine. We concluded:

- host CPU/RAM contention can change simulator wall time;
- deterministic simulated device cycles should remain stable if sources, compiled outputs, and run directories are isolated;
- concurrent activity is unacceptable for protocols that require exclusive process custody or uncontaminated host timing.

The completed M3 comparisons showed exact cycle replication and bitwise scientific replication across paired runs, so the reported simulator-cycle numbers remained valid. Later compiler/evidence campaigns added shared locks, process census/monitoring, fresh namespaces, and sequential invocations to enforce exclusivity.

### 10.6 Start/stop state

The instance was stopped and restarted multiple times to control cost. At the latest verified checkpoint before this document, the AWS console session had signed out when a start was requested, so the machine was not programmatically restarted from this task. Its actual current EC2 state should be confirmed in the AWS console before any D0R5 qualification.

---

## 11. Consolidated result ledger

| Result | Status | Strongest supported conclusion |
|---|---|---|
| Basic CSL, copies, local arithmetic, routing | Completed | Custom WSE-3-targeted programs and basic data movement work in SDK/Fabric Simulator |
| Local memory sweep | Completed | 24,576 raw array bytes compiled in the tested design; 49,152 did not once overhead was included |
| BiCGStab square/rectangle/nonsymmetric | Simulator-completed | Solver correctness and rectangular full-fabric collective behavior |
| CG vs BiCGStab SPD | Simulator-completed | CG used 15.7–23.4% fewer cycles despite more iterations on the matched tested family |
| `collectives_2d` vs SDK allreduce | Simulator-completed | Composed integration was 23.9–65.4% slower on the tested fixed grid |
| QEq FP64 oracle | Completed | Algebra, charge constraint, residual reliability, and warm-start baseline |
| One-PE f32 dual-RHS QEq | Simulator-completed | f32 feasibility through moderate conditioning and an explicit stagnation boundary near κ≈10,000 |
| Generated trajectory | Simulator-completed | Strong temporal coherence; previous state beat linear extrapolation on this fixture |
| C5H12 ReaxFF trajectory | Simulator-completed | Real chemistry source/oracle agreement; extrapolation beat previous state on this trajectory |
| CHO105 sparse dual SpMV | Simulator-completed | Exact ordered-f32 sparse operator replay over 105 PEs |
| CHO105 distributed QEq | Simulator-completed | Full two-RHS frame-zero solve passes chemistry/numerical gates |
| CHO105 16-frame replay | Simulator-completed | Correct deterministic replay for one trajectory and chosen tolerance |
| Exact 2-D exchange | Simulator-completed negative result | ~91% modeled exchange traffic reduction did not beat allreduce cycles |
| Equal-payload snake | Simulator-completed | Same word-hops can differ by 3.696× due to schedule structure |
| Full-solve exact exchange | Simulator-completed negative result | 71.056% modeled traffic reduction was 3.443% slower |
| Dual-RHS batching | Simulator-completed | Fixed-traffic co-packing reduced exact-path cost, but not below control |
| Six-geometry Gate E-A | Simulator-completed | Batching beat split exact in all six rectangles; control still won every rectangle |
| Sparse multicast M4 | Source-only/rejected v1 | No accepted compile/timing result |
| Schedule IR and exact tiny oracles | Completed in abstract model | Deterministic translation and exact optimality for bounded abstract cases |
| Frontier schedulers A1/A1.1 | Completed in abstract model | Useful heuristics with known optimality gaps |
| Generic CSL control D0R3 | Completed | Exact generic 1×1 source accepted by exact recorded toolchain |
| WaferQEq 3×1 target D0R4 | Retained failure | Compiler said success, but insecure output modes prevented accepted custody |
| D0R5 | Prospective, focused tests failing | Permission-only repair is being prepared; 60 passed/14 failed/5 skipped in the current focused set; no compiler invocation yet |
| Physical WSE-3 | Not started | No physical hardware claim exists |

---

## 12. What we learned

### 12.1 Chemistry and numerical lessons

1. **The two-RHS structure is real and reusable.** One QEq Hessian serves two auxiliary solves, and fusing traversal is a meaningful systems target even when recurrences remain independent.
2. **Fresh residuals are mandatory in f32.** Recursive residuals alone can drift or misclassify terminal states.
3. **Predictor ranking is trajectory-dependent.** Previous-state retention dominated on the generated fixture; linear extrapolation dominated on real C5H12.
4. **Conditioning creates an honest f32 boundary.** The κ≈10,000 one-PE case stagnated under the declared budget without numerical breakdown, while κ≈100 converged.
5. **Chemistry provenance matters.** Independent reconstruction of LAMMPS charges was necessary before simulator charge error meant anything.

### 12.2 WSE scheduling lessons

1. **Iteration count is not work.** CG beat BiCGStab in cycles despite more iterations because it used fewer SpMVs, reductions, and vector passes.
2. **Payload word-hops are not latency.** The exact route reduced payload dramatically and still lost.
3. **Geometry and schedule shape matter.** Equal-payload 2-D and snake schedules differed by 3.696×.
4. **Message/task structure matters.** Co-packing two RHS transfers recovered a consistent fraction of the deficit without changing traffic.
5. **Aspect ratio changes the batching effect.** Tall rectangles benefited more than reciprocal wide ones, although the finite campaign did not isolate a pure orientation coefficient.

### 12.3 Research-method lessons

1. **Fail-closed validation found real bugs.** The Gate E host-oracle issues, D0 readiness mismatches, process monitor mismatch, and output permissions were genuine contract defects.
2. **A compiler exit code is not the whole result.** Source identity, process lineage, output integrity, and scientific interpretation must agree before promotion.
3. **Preserving failures prevents accidental overclaiming.** D0R4 proves the target source reached a successful compiler exit, but the project correctly does not call it an authenticated target compile.
4. **Simulator evidence must stay simulator evidence.** Host wall time and derived microseconds are not physical WSE latency.

---

## 13. Claim/evidence boundary

### 13.1 Claims currently supported

The retained evidence supports statements such as:

- The implementations compile and execute on SDK 2.10 WSE-3 Fabric Simulator where explicitly stated.
- The tested numerical outputs satisfy the declared residual, charge, KKT, energy, dipole, and finiteness gates.
- The completed matched simulator comparisons have the reported device-cycle differences.
- The exact-route models reduce the declared source-counted payload word-hops.
- Batched exact transfer beats split exact transfer across all six Gate E-A rectangles.
- In every tested Gate E-A rectangle, the SDK allreduce control remains faster than the batched exact path.
- The tiny abstract schedule oracle and MILP agree on the retained bounded corpus.
- D0R3 establishes only generic CSL syntax compatibility for its exact 1×1 control and recorded toolchain.

### 13.2 Claims not currently supported

The evidence does not support:

- physical WSE-3 latency, throughput, bandwidth, power, or energy;
- CPU/GPU speedup;
- full-wafer strong or weak scaling;
- an asymptotic communication law;
- generalization across chemistry families;
- generalization across system sizes;
- chemical reactions or production ReaxFF MD;
- superiority of exact routing to SDK allreduce;
- a globally optimal scheduler for production cases;
- a completed WaferQEq target backend/runtime path from Experiment 016;
- a strong flagship paper ready for submission.

### 13.3 Why simulator wall time was excluded

Fabric Simulator is CPU-hosted software. Other experiments, operating-system load, compilation, container startup, dense host diagnostics, and artifact transfer can change wall time. Device timestamp cycles are deterministic model outputs for the declared region; wall time is not hardware time. This is why a run could consume minutes on the EC2 CPU while representing hundreds of thousands or millions of modeled PE cycles.

---

## 14. Honest paper-readiness assessment

The project is beyond casual exploration, but it is not yet a complete strong-conference result.

Approximate completion at the latest checkpoint:

| Dimension | Estimated completion | Reasoning |
|---|---:|---|
| Numerical/reproducibility foundation | 80–90% | Strong oracles, fail-closed tests, hashes, source/evidence gates |
| Simulator proof of concept | 65–75% | Real one-/multi-PE QEq and communication campaigns completed |
| Generic backend/compiler path | 55–65% | Generic compatibility established; target compile custody still blocked at D0R5 |
| Chemistry breadth | 20–30% | One small hydrocarbon and one CHO105 family; no diverse battery/corrosion/catalysis set |
| Central publishable claim | 25–35% | Interesting negative result, but missing breadth/scaling/hardware and a winning or deeper predictive model |
| Physical WSE validation | 0% | No allocation or hardware run |
| Overall strong-paper program | about 40% | Substantial foundation, but decisive generalization and hardware evidence remain |

The current work could support a workshop/poster or a carefully scoped simulator/systems report. A strong simulator-centric paper is plausible if the next campaigns produce a general predictive explanation across sizes, geometries, and chemistry families. A flagship WSE performance paper will require physical hardware.

The strongest current story is not “WaferQEq is faster.” It is:

> In a chemically validated 105-PE QEq solve, traffic-minimal routing loses to a high-traffic collective because of wafer execution structure; dual-RHS co-packing consistently recovers latency across geometry. This exposes a design principle for chemistry-specific WSE communication and motivates a compiler/scheduler that optimizes implemented task/message structure rather than traffic alone.

That is potentially publishable, but only after broader evidence and a sharper explanatory/performance model.

---

## 15. Immediate next steps

### 15.1 Finish the current D0R5 gate

This is the immediate engineering priority because it is the narrowest blocker.

1. Repair the terminal identity-failure runner/verifier/closure path exposed by the 14 focused failures.
2. Format the eight reported D0R5 files.
3. Rerun the focused permission/control tests and full compiler-free suite.
4. Regenerate and byte-compare the D0R5 plan.
5. Stage the launcher as executable (`100755`).
6. Review the exact diff to prove no target-package byte changed.
7. Commit, annotate the source tag, and create/hash the private bundle.
8. Start/verify the EC2 instance and use its current public IP.
9. Perform compiler-free Ubuntu qualification in a clean detached checkout.
10. Obtain fresh one-shot approval for the disclosed command.
11. Execute exactly one target compile and retain all outcomes.

### 15.2 If D0R5 succeeds

Proceed incrementally:

1. **F0 output-schema audit:** authenticate compiler outputs and verify that generated structures match the expected target package.
2. **Untimed 3×1 runtime gate:** verify causal transit/terminal behavior and poison/status images without making cycle claims.
3. **Timed minimal backend gate:** only after correctness and custody pass.
4. **Import a small WaferQEq schedule:** prove the generic backend can materialize a chemistry-derived program.
5. **Connect schedule metrics to measured simulator cycles:** test whether batch count, task transitions, critical path, message extents, or geometry explain the observed M3/Gate E behavior.

### 15.3 Build the missing scientific generalization campaign

The next paper-relevant simulator campaign should be preregistered around independent axes:

- **System size:** at least 105, 210, 420, and 840 atoms initially; larger if simulator cost permits.
- **Chemistry family:** at least three families, such as hydrocarbon/CHO, aqueous/ionic or oxide, and a battery/catalysis/corrosion-relevant system.
- **Trajectory:** multiple frames per family, not only frame 0.
- **Geometry:** reciprocal and near-square rectangles at each factorization.
- **Communication arm:** SDK control, split exact, batched exact, and a graph-selective/hybrid candidate.
- **Predictor:** cold, previous, linear, native-LAMMPS history, and residual-gated adaptive selection.
- **Conditioning/tolerance:** separately controlled rather than mixed with size.

Primary endpoints should include:

- chemistry error and convergence reliability;
- total cycles and gather-envelope cycles;
- source-counted traffic;
- batch/message/task counts;
- critical path or epoch count;
- per-PE memory;
- crossover conditions where exact/selective routing becomes competitive;
- a predictive model evaluated on held-out geometry/chemistry cells.

### 15.4 Hardware access timing

We do not need physical WSE access to finish D0R5, run additional simulator campaigns, or draft the method. We should contact hardware providers when the following packet is ready:

- one-page scientific claim and novelty boundary;
- clean private repository and reproducibility instructions;
- simulator correctness over at least three chemistry families;
- a small set of predeclared hardware configurations;
- estimated compile/runtime session needs;
- a clear distinction between simulator findings and requested hardware measurements;
- a professor/PI or institutional sponsor where the access program requires one.

At that point, the request can be concrete: validate a frozen campaign on physical WSE-3, not “help us explore an idea.”

---

## 16. Key artifact map

### Foundational kernels

- [`cerebras-lab/experiments/004_local_memory_budget`](cerebras-lab/experiments/004_local_memory_budget)
- [`cerebras-lab/experiments/007_official_bicgstab_f32`](cerebras-lab/experiments/007_official_bicgstab_f32)
- [`cerebras-lab/experiments/009_cg_bicgstab_spd_scaling`](cerebras-lab/experiments/009_cg_bicgstab_spd_scaling)
- [`cerebras-lab/experiments/010_bicgstab_collectives_2d`](cerebras-lab/experiments/010_bicgstab_collectives_2d)

### WaferQEq numerical and chemistry milestones

- [`wafer-qeq/docs/numerical-contract.md`](wafer-qeq/docs/numerical-contract.md)
- [`wafer-qeq/docs/claims-boundary.md`](wafer-qeq/docs/claims-boundary.md)
- [`wafer-qeq/experiments/000_cpu_oracle`](wafer-qeq/experiments/000_cpu_oracle)
- [`wafer-qeq/experiments/001_single_pe_dual_rhs`](wafer-qeq/experiments/001_single_pe_dual_rhs)
- [`wafer-qeq/experiments/004_trajectory_coherence`](wafer-qeq/experiments/004_trajectory_coherence)
- [`wafer-qeq/experiments/005_reaxff_trajectory`](wafer-qeq/experiments/005_reaxff_trajectory)
- [`wafer-qeq/experiments/006_cho105_sparse_wse`](wafer-qeq/experiments/006_cho105_sparse_wse)

### Schedule/compiler work

- [`wafer-qeq/docs/compiler/WSE_SCHEDULE_IR_V1.md`](wafer-qeq/docs/compiler/WSE_SCHEDULE_IR_V1.md)
- [`wafer-qeq/experiments/008_wse_schedule_compiler`](wafer-qeq/experiments/008_wse_schedule_compiler)
- [`wafer-qeq/experiments/009_exact_schedule_oracle`](wafer-qeq/experiments/009_exact_schedule_oracle)
- [`wafer-qeq/experiments/010_cmps_exact_corpus`](wafer-qeq/experiments/010_cmps_exact_corpus)
- [`wafer-qeq/experiments/012_frontier_scheduler_a1`](wafer-qeq/experiments/012_frontier_scheduler_a1)
- [`wafer-qeq/experiments/013_frontier_scheduler_a11`](wafer-qeq/experiments/013_frontier_scheduler_a11)
- [`wafer-qeq/experiments/014_scaling_a12`](wafer-qeq/experiments/014_scaling_a12)
- [`wafer-qeq/experiments/017_a2_critical_pair_development`](wafer-qeq/experiments/017_a2_critical_pair_development)

### Current backend/custody lineage

- [`wafer-qeq-d0r5-target-v1/experiments/016_generic_csl_backend`](wafer-qeq-d0r5-target-v1/experiments/016_generic_csl_backend)
- [`wafer-qeq-d0r4-failure-recovery-evidence-v1/evidence/experiment016-d0r4-v2-failure-recovery-run-001-20260802`](wafer-qeq-d0r4-failure-recovery-evidence-v1/evidence/experiment016-d0r4-v2-failure-recovery-run-001-20260802)

---

## 17. Chronological timeline

| Period | Milestone |
|---|---|
| June 2026 | Basic CSL kernels, transfers, memory, SAXPY, routing, visualization |
| Mid-July 2026 | Official BiCGStab validation and initial chemistry-kernel audit |
| 18 July 2026 | Deep three-idea selection: WaferQEq, Wafer-Maxwell, WaferWE; WaferQEq chosen |
| 18–19 July | WaferQEq repository, FP64 oracle, one-PE f32 dual-RHS solver |
| 19 July | Generated trajectory coherence and real C5H12 ReaxFF trajectory |
| 19–20 July | CHO105 sparse dual SpMV, distributed solve, trajectory replay |
| 20 July | CG/BiCGStab and communication-control studies; M3 exact exchange and full-solve results |
| 21–22 July | Dual-RHS batching and six-geometry Gate E-A campaign; three amendments before v4 pass |
| 25–27 July | Schedule IR, exact tiny oracle/corpus, frontier schedulers, critical-pair studies |
| 28 July | Private repository metadata and G0 source baseline |
| 28–29 July | G1-S/G1-L source, Linux, and host/toolchain qualification |
| 29–30 July | D0 and D0R1 compiler-observation attempts; retained failures |
| 1 August | D0R2 v1 readiness mismatch, D0R2 v2 process-monitor anomaly, D0R3 recovery source |
| 2 August | D0R3 generic syntax compatibility established; D0R4 target compile attempt and failure recovery |
| 2–3 August | D0R5 permission-only recovery prepared; audit found 14 focused terminal-contract test failures; compiler not invoked |

---

## 18. Glossary

- **CSL:** Cerebras Software Language used to program PE layouts and kernels.
- **Fabric Simulator:** software model of WSE execution used for functional and cycle-level development.
- **WSE-3:** third-generation Cerebras Wafer Scale Engine target.
- **PE:** processing element on the wafer fabric.
- **QEq:** charge equilibration; constrained quadratic optimization for atomic charges.
- **KKT:** Karush-Kuhn-Tucker system used here as the independent constrained-solve oracle.
- **PCG:** preconditioned conjugate gradient.
- **Dual RHS:** the two auxiliary QEq linear systems sharing the same Hessian.
- **Fresh residual:** explicitly recomputed `b-Ax`, rather than only the recursively updated residual.
- **Residual replacement:** replacing a drifted recursive residual with a freshly computed one.
- **Word-hop:** one modeled payload word traversing one route hop; a traffic metric, not a latency metric.
- **DSD:** data structure descriptor used to express local data movement/processing in CSL.
- **Gate:** a frozen experiment stage whose result must pass declared checks before later authority is granted.
- **One-shot claim:** an irreversible named run namespace that forbids automatic retry or overwrite.
- **Custody:** evidence that source, environment, process, output, and retained artifacts have the declared identities and permissions.
- **F0:** the next backend stage after an accepted target compile, focused on output/schema legality before runtime science.

---

## 19. Final current-state statement

We have accomplished considerably more than an exploratory kernel sketch:

- a validated numerical QEq foundation;
- real ReaxFF-derived chemistry inputs;
- one-PE and 105-PE simulator execution;
- a deterministic distributed solve and trajectory replay;
- controlled communication ablations with exact scientific parity;
- a replicated negative result connecting traffic, schedule shape, and cycles;
- a robust fixed-traffic batching result across six geometries;
- abstract scheduling oracles and compiler infrastructure;
- a private, license-defined, evidence-preserving repository lineage.

We have not yet crossed the decisive paper threshold. The result is still narrow in chemistry and size, the best exact communication arm still loses to the SDK control, the Experiment 016 target path has not passed custody after compilation, and there are no physical WSE measurements.

The next meaningful checkpoint is not “write the paper.” It is:

> Repair and complete D0R5, establish an authenticated target compile and minimal runtime backend, then run a preregistered multi-size/multi-chemistry simulator campaign that explains and predicts the communication crossover. Request physical WSE-3 access when that frozen packet is ready.
