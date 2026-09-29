# Research decision review — 23 September, 14:00 UTC label

Read-only evidence and primary-literature review; no new solve, compiler, simulator or VM operation. The filename is a planning label, not a measurement timestamp.

## Verdict

Do not try to rescue a claim that projected CG is inherently better. The centered auxiliary development cases already need 50/51/51 prospective paired traversals versus projected residual-update's 55/55/58, with fewer mathematical SUM phases. Operation widths differ, so native ranking still matters. If a matched, independently accepted centered native solve wins, adopt it as the main baseline. Match instrumentation first: the existing ABI6 has QFP prints whereas ABI8 does not.

The strongest remaining direction is **a resource-feasible, accuracy-qualified mapping for recurrent one/two-RHS sparse solves**. This is a research hypothesis, not demonstrated novelty. CHO105 alone, a faster zero-fill, centering, Neumaier, and batching cannot establish a strong paper.

Parent-reported newly closed vector-fill evidence reinforces this distinction: fixed-baseline slow-PE full interval fell from 446,757 to 357,475 cycles (19.984466%), with all 3,000 outputs bitwise identical. The preset 20% full-interval target was not met; the 26.158% READY-to-DONE result is a different interval and must not replace it. Fill median fell from 90,144 to 863 cycles. This is valuable conventional baseline cleanup, not a new method or measured solver improvement (comparison SHA `24dbd9c36ad8c434a8c13d438c21b5e30b209b4014515d9346c6db4acbd49c43`; this review did not independently replay that new audit).

Evidence reviewed: `RESEARCH_FALSIFIERS_1320UTC.md`, `COMPUTE_MEMORY_CLARIFICATION.md`, `row_owned_1d_baseline_v1/cho105_full_v1/centered_cohort_v1/RESULT.md` (canonical audit `d2c82b62657b5baf94fb21064db09dfc03ccc9cd04dc922cd48265c6a7c74002`), and the older halo prototype's two `STATUS.md` files.

## 1. First choice: memory-bounded sparse exchange for a complete recurrent solver

**Hypothesis.** For cutoff-QEq matrices with repeated applications, bounded concurrent demand-only exchange can preserve complete-row arithmetic while reducing replicated-vector storage enough to enable a stronger paired solver, without paying the arithmetic/redistribution costs of splitting rows. A useful contribution would be a verified scheduling/memory model that predicts when this beats competent full allgather and 2D partitioning—not merely sending fewer words.

**What is already known.** Hypergraph partitioning for SpMV communication volume is established; the SDK supplies 2D hypersparse SpMV, and Orihara/Sakai/Miyajima already study 2D Cerebras SpMV and expose load-imbalance waiting. Near-Optimal Wafer-Scale Reduce models contention, distance and depth. Therefore “sparse halo,” “2D mapping,” “topology aware,” and “fewer word-hops” are not novelty claims. [Hypergraph decomposition](https://doi.org/10.1109/71.780863), [Cerebras SpMV poster](https://www.sca-hpcasia2026.jp/data/poster/post254.pdf), [wafer-scale collective model](https://arxiv.org/abs/2404.15888).

Our own September 9 prototype already passed paired halo and device SpMV on 12 rows/four PEs. It used globally serialized source phases; the full water mappings were host subscription checks only. Do not repeat that toy as new progress. Its archived water graph is not automatically the current frame997 represented matrix. The new work would be concurrent progress/buffer reuse, full linked memory and numerical qualification, with unchanged canonical row order when isolating communication.

**Decisive falsifier.** On one frozen complete 3000-row matrix, construct a bounded concurrent schedule and compare it with the existing exact allgather at identical ownership and RHS widths. Count maximum live buffers, route/queue state, link bottlenecks and synchronization stages; then qualify only the promising operator natively, including all output words and complete linked memory. Reject this direction if the schedule needs O(P) serialized phases, code/control storage consumes the saved vector memory, or the guarded whole-operator cycle advantage disappears. A lower aggregate payload alone is not success. Outlining the auxiliary kernel must be treated as an ordinary baseline optimization before claiming a formulation-dependent memory boundary.

**Novelty bar.** A scheduler plus a prediction that survives new matrices/geometries and complete accepted solves could contribute. Reimplementing established halo exchange, or winning only against our scalar-heavy allgather baseline, would not.

## 2. Second choice: certify when a cheap residual is sufficient

**Hypothesis.** A cheap, conservative residual-error enclosure can select ordinary versus more accurate Hq only when required, while guaranteeing the same represented-system stopping criterion. Mapping and accumulation association then become explicit inputs to the decision, not accidental sources of acceptance changes. This should apply equally to centered auxiliary and projected formulations.

**What is already known.** Reliable residual replacement has quantitative finite-precision analysis; reproducible PCG uses expansions; pSpMV partitions by precision; csDF already provides software extended precision on Cerebras. Merely choosing cheap Hp and accurate Hq, or adding compensation, is covered in principle. [Residual replacement](https://doi.org/10.1137/120893057), [reproducible PCG](https://doi.org/10.1016/j.cam.2019.112697), [pSpMV](https://doi.org/10.1007/s42514-024-00195-x), [csDF](https://sc25.supercomputing.org/proceedings/posters/poster_files/post112s2-file3.pdf).

**Decisive falsifier.** First use existing saved near-converged vectors/products, not new trajectories. Freeze a conservative rowwise rounding bound and test whether it certifies the fixed stop decision across existing orderings without borrowing FP64 truth into the decision. Report certified accept, certified reject and inconclusive separately. If the bound is nearly always inconclusive around the threshold, or its evaluation costs as much as accurate Hq, abandon this selector. Ordinary gamma-n bounds may be far too loose; that is a plausible failure, not something to conceal by fitting thresholds. Any later native test must pay the estimator and fallback work and preserve the original gates.

**Novelty bar.** The possible contribution is a useful, provably safe and inexpensive map-dependent decision rule under WSE storage constraints. It is not a new reliable-update idea. No such rule has been demonstrated here.

## Single highest-information next experiment if centered native wins

**Choose the full-matrix concurrent-halo feasibility falsifier in item 1**, reusing the old subscription/protocol infrastructure but authenticating the current complete matrix. Freeze one partition and one RHS-pair input; do not add a solver, chemistry regime or ordering search. The first output should be an executable bounded communication schedule and its complete storage/stage census, not another payload-count table. This directly tests whether abandoning N-vector replication is an actionable route out of the current scaling limitation. If it fails, stop extending that implementation and evaluate the strong existing 2D/matrix-free alternatives instead.

Before that research experiment, finish the already queued fair uninstrumented native comparison and ordinary code-size control. They establish the baseline; they are not the contribution. By 19:00 UTC, a reliable decision on whether the new schedule is worth building is realistic. A robust multi-regime accepted-solve demonstration is not promised. Do not start another hours-long 3000-row full solve merely to accumulate activity.

## Application and publication limits

LAMMPS already solves S/T in parallel and offers a matrix-free ReaxFF option, so both belong in a serious baseline discussion. The CS-3 sparse study streams coefficients and evaluates wide dense features; its result is neither the same resident two-RHS problem nor permission to omit it from related work. [LAMMPS](https://docs.lammps.org/fix_qeq_reaxff.html), [CS-3 sparse kernels](https://arxiv.org/html/2604.27985v1).

Keep represented-H32 error separate from source-H64 error and from physical force error. Existing residual/charge gates are numerical contracts, not proof of necessary chemical accuracy. iQEq already evaluates tolerance-dependent charges, forces and dynamics for a different Gaussian/Ewald model; our cutoff-ReaxFF relevance still needs its own validation. [iQEq](https://arxiv.org/html/2502.07907v2). Energy-only agreement would not establish force or trajectory fidelity.

Simulator cycles and actual compiled memory can support a controlled architectural study. They cannot establish physical-wafer throughput, energy or GPU superiority. The existing frames are correlated development data. Neither proposed pivot presently establishes publication-level novelty; both are preferable to claiming a new algorithm from known-method ports.
