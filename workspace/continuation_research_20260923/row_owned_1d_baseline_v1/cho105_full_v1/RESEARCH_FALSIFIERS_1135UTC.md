# Research decision after the strong auxiliary baseline

23 September 2026, approximately 11:35 UTC. Bounded primary-source and retained-evidence review; no experiment or VM operation. The additional-frame sources remain frozen. This supplements the earlier precision and contribution notes rather than replacing their historical results.

## Most defensible research question

**Which resident QEq formulation reaches the same independently accepted charge solution at lowest cost under a fixed per-PE memory budget: constrained residual-update CG or a properly paired two-RHS auxiliary solve?**

Arithmetic accuracy, history initialization and communication belong inside that comparison. A useful paper result would be an explained, reproducible crossover, with compiled total memory and complete accepted-solve cost. We do not currently have that crossover. A small native win over our heavily projected P2 implementation establishes implementation progress; it does not establish a new solver, a superior QEq method, or broad wafer-scale efficiency.

The paired baseline changes the immediate interpretation. The retained, independently audited CHO frame-0 auxiliary case has 113 useful H products and258 logical sums. Its separately audited dependency schedule has **60 matrix traversals and145 mathematical collective phases**, compared with the residual-update host control's53 H traversals and187 mathematical phases. Pairing does not eliminate the113 vector products, and145 is not a native phase count. Nevertheless, presenting53 versus113 as a latency advantage would omit the baseline's main optimization. See `auxiliary_baseline_v1/batched_ledger_v1/result-v1.json` and `host_tools/cases/residual_update/result.json`.

## What the primary sources already cover

| Source inspected | Established overlap and implication |
|---|---|
| Gould, Hribar and Nocedal, *On the Solution of Equality Constrained Quadratic Programming Problems Arising in Optimization*, SISC2001; author technical report, section6, especially general-G section6.2 | Reuses information from the preconditioning/projection operation to update the residual and reduce projection work while addressing floating-point loss. Our constrained residual-update policy is an implementation of established mathematics. Any speedup from removing avoidable P2 operations is a strong baseline correction, not numerical novelty. [Primary report](https://epubs.stfc.ac.uk/manifestation/170/raltr-1998069.pdf), [published paper](https://epubs.siam.org/doi/abs/10.1137/S1064827598345667). |
| Kylasa, Aktulga and Grama, *PuReMD-GPU*, JCP2014, section4.3 | Derives the two auxiliary systems and charge reconstruction, uses diagonal-preconditioned GMRES, and motivates extrapolated guesses from prior timesteps. This paper is not evidence for paired CG specifically. It does establish that a zero-start-only comparison omits an important conventional QEq optimization. [Primary paper](https://aiichironakano.github.io/cs653/Kylasa-PuReMD-GPU-JComputPhys14.pdf). |
| Current LAMMPS QEq documentation and Kokkos source, `cg_solve`/`TagQEqInitMatvec` | Kokkos processes S/T together. Its source has two-component reductions, paired SpMV, separate convergence bits and independent S/T history extrapolations. Paired QEq CG and shared communication therefore cannot be our novelty. Its double reductions and production tolerance differ from our FP32 experiment, so do not claim numerical equivalence. [Official documentation](https://docs.lammps.org/fix_qeq_reaxff.html), [primary implementation](https://raw.githubusercontent.com/lammps/lammps/develop/src/KOKKOS/fix_qeq_reaxff_kokkos.cpp). |
| Clark et al., *Solving Lattice QCD systems of equations using mixed precision solvers on GPUs*, sections5.2–5.4 | Cheap iteration arithmetic with more accurate residual/solution updates, restart costs, storage constraints and time-to-solution evaluation are established. Our FP32 Neumaier checkpoint differs from using a wider format and is not this paper's nonrestarting reliable-update scheme. The accuracy/cost principle is already known. [Primary paper](https://arxiv.org/html/0911.3191). |
| Shah, Di and Becchi, *Exploring Sparse Matrix Multiplication Kernels on the Cerebras CS-3*, arXiv2026, sections2.4,3.1,4 | Studies streaming, replication, local memory, padding and host/device serialization for sparse kernels. Its reported SpMM setting uses256 dense columns, unlike our two RHSs; transferring its speedups is unjustified. Generic Cerebras sparse mapping or memory-aware batching is insufficient novelty. Our possible distinction is complete accepted constrained solves and their accuracy/formulation tradeoff. [Primary preprint](https://arxiv.org/html/2604.27985v1). |

This is a targeted overlap review, not a first/only-claim clearance. The papers' performance numbers are not comparable baselines for our simulator measurements.

## Two discriminating experiments for today

### 1. Let paired auxiliary QEq challenge the proposed winner

Use the already drafted `paired_operator_v1` rather than another single-vector optimization. First qualify its one/two-active-lane transitions, four-word guarded SUM, every retained output and complete compiled memory. Preserve per-lane forward arithmetic, inactive-lane freezing, the audited refinement policy and final gates. Then, if this component passes within the remaining time, integrate the unchanged frame-0 auxiliary control and compare its complete accepted native solve against ABI6 using matched startup/terminal timing and validation costs. Include active-mask/guard and correction work; pay two products when both lanes are active.

**Falsifier:** the paired auxiliary solver matches or beats ABI6, or ABI6's advantage is attributable only to unmatched guards or stronger auxiliary stopping. Then drop a universal constrained-solver superiority claim. A sign change with size or compiled-memory feasibility would instead motivate the crossover question. A component-only result can screen this prospect, but must remain an operator result; a saved phase model cannot stand in for an accepted batched solve.

This is feasible as a bounded progression on the35-PE complete system, not a guarantee that a new full state machine will be ready today. Do not spend the entire window on a fresh3000-row full run. If integration is not qualified, retain the actual component measurements and state the missing baseline explicitly.

### 2. Test whether the apparent advantage is a cold-start artifact

Freeze exactly two new frame-1 host cases: residual-update and auxiliary, each initialized from its **own independently accepted frame-0 endpoint**. Use a common zero-order previous-state history policy, unchanged matrix arithmetic and gates, and pay the initial fresh H/constraint checks. Use q for the constrained method and its own s/t for auxiliary; no reference or competitor history. Reuse the already fixed frame-1 cold cases as controls after their audits, without rerunning or choosing a better endpoint.

The auxiliary kernel already admits histories and pays Hx for nonzero guesses; its current convenience adapter fixes those histories to zero. The constrained cold core needs an explicit additive warm-start derivative using the retained `continuation_research_20260911/linear_q_v1/candidate/core.py` initial-paid-checkpoint pattern. Its current cold wrapper must not merely overwrite q while retaining the zero-start residual. The independent auditor must permit and replay paid nonzero initialization H instead of assuming every initial H was elided. These are small but real changes that require source review before the two cases.

**Falsifier:** a simple method-owned warm start removes or reverses the work advantage. This would make a cold-solve speedup a limited startup result. If the advantage survives, it supports further evaluation but does not establish production-MD superiority: stronger cubic/quadratic histories, contiguous paid startup and multiple independent systems remain missing. The existing frames1/7/15 cold cohort is useful development coverage, not a substitute for this test or a held-out set.

## Publication boundary

Known-method cleanup, exact-copy allgather replacing a zero-SUM surrogate, compensation, and fitting one resident solve are valuable engineering results. None alone supplies strong novelty. A potentially publishable contribution is a measured, predictive solver/representation decision boundary that remains valid with paired auxiliary processing, method-owned histories and fixed acceptance targets. It also needs more than two sizes from correlated/development data. Today can falsify this direction or secure its next evidence point; it cannot honestly establish broad generality.

Source-H64 versus represented-H32 sensitivity must remain visible. An algebraically accepted H32 charge is not automatically a force/energy/trajectory-accurate QEq result. Simulator cycles support matched implementation comparisons, not physical-wafer throughput, energy, or CPU/GPU superiority. Neither a timed-out solve nor a failed endpoint is a speedup denominator.
