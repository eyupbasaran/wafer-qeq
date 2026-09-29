# Research decision: accurate parallel QEq checkpoints

Review date: 2026-09-23. Local evidence and primary literature only. No new compiler, simulator, solver or remote operation was performed for this review.

## Recommendation

Continue the compensated parallel checkpoint experiment, but treat its first successful product as an engineering milestone. A credible research question is:

**How should arithmetic accuracy be distributed across a memory-constrained 2D sparse operator so that a constrained iterative solver reaches a verified solution quickly?**

The possible contribution is an experimentally supported accuracy/memory/time trade-off, including an explanation of when local accumulation or distributed merging needs extra accuracy. Neumaier summation, residual replacement, projected QEq, and the SDK's 2D distribution are established techniques. Combining their names does not establish novelty. A single successful frame would remain a narrow demonstration.

## What the preserved evidence establishes

- `parallel_checkpoint_screen_v1/final-audit-v1/result.json`: the ordinary native 40x25 product on the preserved CPU q55 passed protocol/custody checks and failed the numerical screen. Its true projected residual was 3.5008657895e-7; the host FP64 residual proxy formed from its native product was 7.6344794483e-7; projected product error was 7.0839744349e-7. Both the online-proxy threshold and product budget are 5e-7. The independent endpoint gates for the input charge vector passed.
- This demonstrates a **host-proxy false-rejection risk on one acceptable input**. It does not show an actual device stopping decision, false acceptance, a newly generated solution, or failure of a complete native solver.
- `compensated_spmv_candidate_v1/directional_model/result-v1/result.json`: all 12 fixed host-model cases passed. They cover three charges from one frame, two globally uniform own-chunk assignments and two owner orders. They do not cover every mixed native assignment or arrival order.
- The scalar arithmetic microprobe passed its exact native audit. That supports the tested compiler primitives and reset behavior, not the accuracy or speed of the complete sparse operator.
- At this review, `compensated_spmv_candidate_v1/READINESS.md` still records an uncompiled operator. Its extra declared correction arrays occupy 972 bytes per PE; linked memory and performance remain unknown.

The observed discrepancy is worth investigating. It is not yet a publishable performance result. Product-sum cancellation and cancellation when forming Hq + chi are different mechanisms and should be reported separately.

### Earlier results that constrain the plan

This question was already proposed in the September 10 architecture review. This memo refines that existing direction; it does not identify a new research idea.

- `continuation_research_20260910/native192_compensated_v1/RESULT.md` already establishes native both-stage Neumaier accuracy on a 192-row principal submatrix: maximum product error fell by 25-50%, while the matched instrumented interval increased by 94.6%. Exact observed-stage replay passed. The missing evidence is full-3000 native accuracy, fit and useful accepted-solve cost.
- `continuation_research_20260910/vision_gate_v1/RESULT.md` already compares six formulations on 54 saved states. Complete-row Kahan outperformed the trees in evaluation error. Error was insufficiently concentrated to justify a tiny selective-row mask; conservative roundoff proxies were too loose. Keep adaptive row selection and online certification deferred. Stage placement is a smaller missing ablation, not evidence for a row selector.
- `continuation_research_20260910/blocked_checkpoint_v1/RESULT.md` already closes a changed-trajectory host test: blocked and full-row pairwise both required 58 updates, seven checks and six restarts. No work-count gain was shown.
- `continuation_research_20260911/reliable_auxiliary_v1/RESULT.md` closes the once-missing conventional comparator. All 20 frames passed the common algebraic gates. The earlier `native_kahan_hq_v2/review/NEXT_QUESTION.md` is superseded on that point; do not rerun its proposed comparator.

## Prior art and the boundary of our claim

| Primary work | Established result relevant to us | Consequence for our claim |
|---|---|---|
| [Iakymchuk et al., Reproducibility strategies for parallel PCG, 2020](https://doi.org/10.1016/j.cam.2019.112697); [author manuscript](https://orbit.dtu.dk/files/254095184/JCAM_R3_Reproducible_PCG_12.pdf) | ExBLAS and lighter floating-point expansions improve accuracy and reproducibility in parallel PCG. The study explicitly addresses reduction arithmetic and compiler transformations. | Accurate parallel PCG, expanded accumulators, and checking FMA/reassociation are already established. Our current Neumaier implementation also does not promise their bitwise reproducibility. |
| [Clark et al., mixed-precision lattice-QCD solvers, 2009/2010](https://arxiv.org/abs/0911.3191) | Reliable updates combine inexpensive iteration arithmetic with more accurate residual information in GPU Krylov solvers. | Inexpensive iterations with accurate checkpoints are not a new solver concept. |
| [Yamazaki, Carson and Kelley, mixed-precision s-step CG with residual replacement, IPDPS 2022](https://ieeexplore.ieee.org/document/9820637/) | Selective higher precision and residual replacement improve the attainable accuracy and time-to-solution of communication-reducing CG. | Accuracy versus communication is an existing research area. We need a specific result from wafer-local memory constraints and distributed sparse accumulation. |
| [Luczynski et al., Near-Optimal Wafer-Scale Reduce, HPDC 2024](https://arxiv.org/html/2404.15888v2) | Models depth, distance, contention and traffic, and designs/benchmarks wafer-scale reduction algorithms. | Collective topology and cycle modeling are strong prior art. Our promising distinction concerns sparse operator error and solver acceptance; it is not a new general AllReduce. |
| [Cerebras SDK hypersparse SpMV](https://github.com/Cerebras/sdk-examples/tree/master/benchmarks/spmv-hypersparse); [official source README](https://raw.githubusercontent.com/Cerebras/sdk-examples/master/benchmarks/spmv-hypersparse/README.rst) | Provides the underlying distributed sparse kernel and benchmark implementation. | Preserve SDK attribution. A 2D mapping by itself is not ours. Use its ordinary arithmetic as the matched implementation baseline. |
| [Kocer et al., iterative QEq for 4G-HDNNPs, JCP 2025](https://arxiv.org/abs/2502.07907) | Iterative QEq replaces a direct solve in a Gaussian, long-range electrostatic model and evaluates efficiency and accuracy in molecular dynamics. | Iterative QEq and accelerator relevance are established. Their dense/long-range operator and model differ from our represented sparse H32, so their scaling is not a direct performance baseline. |
| [Kaymak et al., GPU-accelerated QEq for shadow MD, 2025](https://arxiv.org/abs/2503.21176) | A shadow-dynamics formulation addresses the tight-convergence cost of conventional flexible-charge dynamics and implements GPU electrostatics. | Do not claim every useful QEq calculation requires our current tolerance or solver. A chemistry-wide superiority claim would require matching the physical model and MD observables. |

This is a bounded review, not proof that no closer paper exists. In particular, the official ISC 2026 program lists a Cerebras SpMV poster; its full method has not been reviewed here. A broad first/only claim would be premature.

## Three experiments, in order

### 1. Locate the error and test the smallest effective compensation

**Question:** Does the useful accuracy improvement come from local directional sums, the owner merge, or both?

First finish the pending native candidate's compile, memory audit and exact q55 screen. Do not tune its thresholds. In parallel, a new bounded local model can compare four fixed placements: ordinary/ordinary, compensated local/ordinary owner, ordinary local/compensated owner, and compensated at both. Keep the directional merge definition explicit; a local compensated arm must carry both directional corrections into that merge. Add Kahan-at-both as an established same-precision control.

Use q48, q54 and q55 as development cases, retain raw per-row products, and decompose error into product rounding, local partials and owner merging with FP64 diagnostic controls. Report absolute error normalized by the existing projected chi norm, as well as cancellation indicators. A model identifies candidates; it cannot substitute for native results.

Freeze one candidate before evaluating held-out charges/frames. Native scope should initially remain one product per admitted session, not silently extend the current epoch-1 contract to repeated calls. If a cheaper arm passes all fixed tests, it becomes a *new separately frozen candidate*, not a retroactive modification of the first experiment.

**Useful result:** one placement demonstrably uses less compiled memory or fewer matched cycles while retaining the same endpoint-relevant accuracy. **Falsifier:** no placement improves the accuracy/cost frontier, the full compensated native product fails, or the effect disappears on held-out inputs. A full-compensation pass alone is implementation progress, with weak novelty.

### 2. Test whether partitioning changes the accuracy/cost choice

**Question:** Can a layout that looks good for memory and communication be inferior once a fixed residual-accuracy requirement is imposed?

Run host-only, source-faithful grouping studies first. A compact fixed grid such as 40x25 versus 50x20 keeps 1,000 PEs and 3,000 rows constant while changing local row/column extents. Use only layouts the existing packer can validate; do not assume every factorization is supported. Compare the preserved original ordering and existing seed-0 ordering, with ordinary and fully compensated arithmetic. This is a small hypothesis test, not a large search for a favorable permutation.

Report projected product error, per-stage error, maximum local nnz/storage, and model assumptions. Where feasible, include fixed mixed own-chunk assignments and several fixed merge orders; do not describe a finite sample as an order-independent guarantee. Native validation should be limited to the most discriminating supported case after the first candidate succeeds. More compiler jobs are not justified by nearly identical host predictions.

**Useful result:** a stable interaction between layout and required compensation, with a simple selection rule frozen before held-out validation. **Falsifier:** ordinary/compensated accuracy rankings are essentially unchanged, the predicted effect fails natively, or the selector cannot beat the same fixed compensated layout. If this happens, keep the simpler kernel and drop the layout-policy claim.

### 3. Measure cost to a verified solver endpoint

**Question:** Does parallel accurate Hq reduce the cost of obtaining an independently verified charge solution?

Proceed only after native product accuracy and linked solver memory fit pass. First compare checkpoint arithmetic within a fixed solver, starting state, preconditioner and stopping gates. Include all reductions, projection, vector updates and checkpoint work. Count rejected checkpoints, iterations, native online decisions and independent endpoint outcomes. A run that does not finish is censored, not a speedup denominator. The longer-term solver comparison must also include the already qualified conventional control described below.

A bounded near-endpoint restart from a saved charge may cheaply test the closed-loop stopping machinery first. Recompute a consistent initial residual and search direction; do not label it continuation of the old trajectory. Such a restart is an integration test, not an end-to-end solve or a speed comparison with the existing 55-update CPU control. A subsequent solve from the common initial state is required for the main claim.

**Useful result:** lower measured simulator cycles to the same verified endpoint, with documented memory fit and repeatability, across held-out QEq frames. **Falsifier:** extra arithmetic removes the expected benefit, another operation dominates, the stopping decision still disagrees with the independent audit, or the full solve does not complete. A faster product alone cannot answer this question.

## The conventional solver comparator is already available

The reliable pure-auxiliary control solves Hs=-chi and Ht=-1, then reconstructs q=s-(sum(s)/sum(t))*t and applies the shared charge checkpoint. It uses its own four-slot auxiliary histories and the source cubic-s/quadratic-t predictors. Rejected checks trigger fresh compensated auxiliary residuals and ordinary PCG correction solves. The frozen policy required two refinement rounds on every inspected frame; all work and private-history updates were paid.

The completed full window, including startup, has this ledger:

| Accepted host method | Ordinary H | Accurate H | Logical scalar sums |
|---|---:|---:|---:|
| Linear-q projected correction | 828 | 120 | 9,200 |
| Auxiliary-seeded projected correction | 1,009 | 87 | 5,547 |
| Reliable pure auxiliary | 1,532 | 140 | 3,744 |

Thus projected correction is unnecessary for accuracy on this development window. It potentially exchanges fewer matrix applications for more reductions; there is no demonstrated runtime winner. The new parallel checkpoint is a reusable operator improvement and must be made equally available to viable competitors. The accurate auxiliary products Hs and Ht need their own validation; the q55 Hq screen cannot qualify those inputs automatically.

The cheapest remaining discriminator is a source/saved-event-only extension of the existing phase ledger to the reliable auxiliary arm. `native_checkpoint_v1/phase_ledger/evidence-v2/LEDGER.md` already gives 8,112 prospective packed phases for linear-q and 4,943 for hybrid. Do not recompute those completed ledgers. Count auxiliary initialization, updates, fresh-residual work, reconstruction, common charge checks, guards and paid rejected checks with the same packing rules. The relevant sources are `reliable_auxiliary_v1/kernel.py`, `driver.py`, its saved frame events, and `comparison-v1/comparison.json`.

Then construct a sensitivity region in ordinary-H, accurate-H, collective and vector/history costs, using only matched full-3000 observations when available. This is an architecture-cost model, not a measured solver speedup. It can reveal whether implementing another solver is worth the cost. Existing host branch counts remain conditional: changed native arithmetic requires endpoint/trajectory requalification. A complete matched native solve is ultimately needed for a runtime claim. Startup must remain visible; extending the sequence to dilute it would change the comparison.

## Overnight decision and publication standard

Prioritize one native compensated product and the local placement ablation. This gives a decisive technical result even if the hypothesis fails. Prepare the partition experiment while the one approved compiler/runtime job runs; avoid concurrent heavyweight simulator jobs on the shared VM. Escalate to the solver only when native accuracy and memory are established. Do not promise that several full compiles and complete solves will fit within a few hours.

The current 5e-7 product budget is an offline screen against a reference. With the reference projection/norm, a 5e-7 proxy residual plus a 5e-7 product error bounds the true residual by 1e-6 via the triangle inequality. Actual device projection/reduction error must still be measured. This is not yet a cheap deployable online certificate.

For a paper, the minimum credible package is a completed solver or a clearly delimited operator study, multiple genuinely distinct matrices or frames with held-out validation, strong same-precision baselines, matched cycle and compiled-memory measurements, and a mechanism that predicts when the method helps. Saved iterates from one matrix are not independent test problems. Chemistry claims additionally require justified error tolerances and energy/force or trajectory validation; charge residuals alone do not establish that.

My assessment: full-3000 checkpoint qualification is useful unfinished work, and the stage-placement ablation can cheaply determine whether a smaller implementation is viable. Much of the conceptual planning and the conventional host comparison already exists. The project now needs completion and a decisive native cost result more than another renamed research question. Current evidence does not establish a remarkable improvement or conference acceptance. If only the known benefit of compensated summation remains after these tests, present it as a careful implementation result and narrow the publication target accordingly.
