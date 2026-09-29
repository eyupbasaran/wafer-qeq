# WaferQEq on Cerebras WSE-3 — Presenter Brief

## Executive summary

WaferQEq studies charge equilibration for reactive-molecular-simulation workloads on the Cerebras WSE-3 execution model. QEq repeatedly solves two related linear systems with the same Hessian, creating opportunities for shared sparse traversal, persistent trajectory state, one-atom-per-PE ownership, and co-packed communication. We implemented and validated an independent FP64 KKT oracle, a fused two-RHS PCG solver with independent convergence state, one-PE f32 kernels, ReaxFF-derived chemistry cases, and a distributed 105-PE sparse solver using Cerebras SDK 2.10 Fabric Simulator.

The central result is deliberately negative and controlled. In the complete CHO105 frame-zero solve, an exact 2D owner-word route reduced source-counted modeled payload word-hops by **71.056%**, yet increased Fabric Simulator device cycles by **3.443%** relative to the SDK allreduce control. The completed exact path removes zero-filled ADD-allreduce payload, but it is still an owner-word allgather/store that materializes the same 210-slot two-RHS vector on every PE; it is **not** graph-selective row-only delivery. An equal-payload routing experiment and a fixed-traffic batching experiment show why the result matters: payload volume alone is not a sufficient latency model. Co-packing both right-hand sides improved the exact implementation in all six tested 105-PE geometries, but the SDK control remained faster in all six.

The intended takeaway is:

> Wafer-scale chemistry communication must be optimized for implemented schedule structure—route shape, message organization, task activation, synchronization, DSD transfers, and geometry—not for payload word-hops alone.

All reported timings are **WSE-3 Fabric Simulator device cycles**. There are no physical-WSE, CPU/GPU speedup, full-MD, or universal-scaling claims.

Each slide's PowerPoint speaker notes contain a presenter-facing explanation and a [Sources] block with the exact local evidence paths.

---

## Main presentation talk track

### Slide 1 — WaferQEq on Cerebras WSE-3

- Open with the scope: “This is a WSE-3-targeted chemistry study executed with SDK 2.10 Fabric Simulator using f32 kernels.”
- State that CPU code is used only as an independent numerical oracle.
- Give away the central result: modeled payload fell by 71%, but complete-solve cycles increased.
- Explicitly say that no physical WSE-3 measurement has been made.

**Transition:** What recurring chemistry problem creates this solver and communication workload?

### Slide 2 — Why charge equilibration matters

- In ReaxFF and some charge-aware ML potentials, atomic partial charges respond to the current chemical environment.
- As atoms move, charge equilibration may be required repeatedly along a trajectory.
- QEq minimizes a quadratic electrostatic energy while enforcing a specified total charge.
- The result is repeated sparse linear algebra plus a global constraint.
- The project validates the QEq stage on ReaxFF-derived inputs; it does not claim complete reactive MD or observed reactions.

**Transition:** The charge constraint gives QEq a useful two-system algebraic structure.

### Slide 3 — QEq naturally contains two related solves

- Introduce only the high-level constrained objective.
- Explain that the solution can be reconstructed from two systems sharing the same Hessian: an electronegativity response and a constant-vector response.
- Matrix coefficients and operator traversal can be shared.
- Each RHS keeps its own PCG recurrence, scalars, active mask, fresh-residual check, and stopping state.
- Say **fused two-RHS PCG**, never block-CG.

**Transition:** This shared-data, independently converging structure maps naturally to persistent local state on a PE mesh.

### Slide 4 — Why a wafer-scale mesh is relevant

- Define a **processing element (PE)** before using the term extensively.
- A PE has local compute, local memory, and a router on the programmable 2D mesh.
- The MPI analogy is a lightweight rank owning local state; it is not a CPU or GPU core.
- CHO105 maps one atom, one fixed-union sparse Hessian row, and solver state to each of 105 PEs.
- Persistent local state and explicit scheduling are the attraction—not merely “more cores.”

### Slide 5 — What we actually implemented

- Implemented: KKT oracle, numerical contract, fused two-RHS PCG, fresh residuals, fail-closed handling, one-PE and 105-PE CSL paths, chemistry validation, owner-word communication, batching, geometry harness, and scheduling infrastructure.
- Reused: QEq and PCG mathematics, trajectory warm-start ideas, LAMMPS/ReaxFF inputs, CSL/compiler/Fabric Simulator, DSD primitives, and SDK allreduce control.
- Do not claim invention of QEq, PCG, ReaxFF, warm-started QEq, or a general-purpose collective.

### Slide 6 — Trajectory coherence: predictor ranking changes

The displayed iteration counts are **sums of synchronized updates over steady frames 1–15**, not per-frame counts.

- Generated 32-atom fixture:
  - Cold: 60 updates, 5,669,235 cycles.
  - Previous: 2 updates, 2,185,964 cycles, 2.593× versus cold.
  - Linear: 12 updates, 3,067,672 cycles, 1.848× versus cold.
- Real 17-atom C5H12 ReaxFF fixture:
  - Cold: 340 updates, 7,499,771 cycles.
  - Previous: 171 updates, 4,134,454 cycles, 1.814×.
  - Linear: 108 updates, 2,916,099 cycles, 2.572×.
- Previous state wins on the generated fixture; linear extrapolation wins on C5H12.
- Supported conclusion: predictor usefulness is trajectory-dependent, motivating residual-probed adaptive selection.
- All declared gates passed; worst device-versus-LAMMPS charge error was approximately 5.89×10⁻⁵ e.

### Slide 7 — From one PE to 105 distributed atoms

- CHO105 composition: H60/C25/O20.
- 105 atoms map to 105 PEs; baseline layout is 15×7.
- The visible grid is a schematic subset, not a 24-PE experiment.
- M0 dual SpMV region: 9,864 cycles and zero error versus the ordered-f32 host calculation. The region also includes packed allreduce and checksum, so it is not pure local-SpMV latency.
- M1 frame-zero solve: 43 synchronized updates, 1,185,126 cycles.
- M2 16-frame replay: 331 synchronized updates, 9,548,166 summed cycles.
- The milestones were deterministically replicated. This is a distributed testbed, not a scaling result.

### Slide 8 — The communication hypothesis

- SDK control: optimized allreduce over a larger zero-filled/global representation.
- Completed exact 2D path: propagates one owner word per PE and per RHS, eliminates zero-filled ADD payload, but still reconstructs the same 210-slot vector on every PE.
- It introduces more explicit route, message, task, callback, and completion structure.
- It is **not** graph-selective row-only multicast; graph-selective M4 is source-only and has no accepted timing result.
- Both arms execute the same numerical solve and pass parity checks.
- The falsifiable question: “Does sending much less modeled payload reduce complete-solve cycles?”

### Slide 9 — 71.056% fewer modeled word-hops, but 3.443% more cycles

- SDK control: 1,196,301 cycles and 13,343,702 modeled payload word-hops.
- Exact owner-word route: 1,237,495 cycles and 3,862,202 word-hops.
- Difference: 9,481,500 fewer word-hops (−71.056%), but 41,194 more cycles (+3.443%).
- The exact path replaced 43 active `gather_p` calls; nine `gather_x` collectives remained unchanged.
- Of the 41,194-cycle deficit, 40,721 cycles were inside gather envelopes and 473 outside.
- All scientific and provenance gates passed, so this is a performance result rather than a correctness failure.
- Repeat: simulator device cycles, not host wall time or physical-WSE latency.

### Slide 10 — Payload word-hops are not a latency model

- Exchange-only control: 242,340 word-hops, 5,894 cycles.
- Exact 2D: 21,840 word-hops, 6,888 cycles—90.99% fewer word-hops, but 994 more cycles.
- Equal-payload Hamiltonian snake: the same 21,840 word-hops, but 25,455 cycles.
- The snake is 3.696× the exact-2D cycle count at identical modeled word-hops.
- Therefore, word-hop equality does not imply cycle equality.
- Route depth, message count/size, task activations, callbacks, completion synchronization, DSD organization, and geometry are hypotheses—not isolated causes.

### Slide 11 — Dual-RHS batching recovers latency

- Split and batched exact transfer have identical modeled word-hops.
- Gate D baseline:
  - Gather: 316,480 → 264,837 cycles, saving 51,643 or 16.317935%.
  - Full solve: 1,258,006 → 1,204,084 cycles, saving 53,922 or 4.286307%.
  - Batched exact remains 7,869 cycles slower than the matched SDK control.
- Gate E-A tests six rectangles: 3×35, 35×3, 5×21, 21×5, 7×15, and 15×7.
- Batching beats split exact in 6/6; SDK control beats batched exact in 6/6.
- Do not merge Gate D with Gate E-A’s 15×7 row: Gate D uses 43 gathers; Gate E-A uses 50 and a separate protocol/binary.

### Slide 12 — Current status and next research checkpoint

**Completed:** numerical and chemistry gates; one-PE and 105-PE CSL implementations; M0–M3; exact/control comparisons; batching across six geometries.

**Not established:** physical-WSE performance; CPU/GPU speedup; multi-size or multi-chemistry generalization; production matrix-free QEq; exact routing beating SDK control; a universal cycle model.

**Next:** finish D0R5; connect scheduler metrics to cycles; run preregistered multi-size/multi-chemistry experiments; test graph-selective or hybrid routes; request physical WSE access after freezing the simulator packet.

D0R5 is an unfrozen compiler-free repair. The **last recorded 3 August audit** states 60 passed, 14 failed, and 5 skipped, with eight files requiring formatting; this is not a freshly retained 9 August test log. No D0R5 compiler, runtime, simulator, or hardware invocation has occurred. D0R5 does not invalidate the completed M0–M3 evidence.

---

## Appendix talk track

### Slide 13 — QEq algebra and reconstruction

- Walk through the constrained objective, total-charge constraint, KKT stationarity, two auxiliary systems, and reconstruction.
- Note that `Ht = −1` is equally valid if the reconstruction sign changes consistently.
- Shared H and traversal do not imply shared Krylov state.

### Slide 14 — Numerical reliability gates

- Fresh residual means explicitly recomputing `b − Hx`.
- Require finite terminal state, independent RHS masks, neutrality, and KKT checks.
- Residual replacement controls recursive-residual drift.
- Withhold charge reconstruction after failed convergence.
- κ≈100 converged; κ≈10,000 reached the declared 1,024-update boundary without non-finite breakdown.

### Slide 15 — One-PE f32 convergence boundary

- Use the table to show small exact cases, independent stopping, fixed-chain cases, and the conditioning boundary.
- The κ≈10,000 row is expected max iterations, not convergence.

### Slide 16 — CHO105 M0/M1/M2 validation

- M0: 9,864 cycles; ordered-f32 error 0.
- M1: 43 updates; 1,185,126 cycles; max charge error 7.674×10⁻⁵ e; neutrality 1.419×10⁻⁶ e; scaled KKT 3.873×10⁻⁶.
- M2: 331 synchronized updates; 9,548,166 cycles over 16 frames.

### Slide 17 — Communication ablation ledger

- Use this slide when asked whether the central result depends on one timing comparison.
- It connects exchange-only, equal-payload, one-update, complete-solve, and fixed-traffic batching evidence.

### Slide 18 — Six-geometry batching campaign

- All layouts use 105 PEs.
- Orientation effects are descriptive, not a universal law.
- Batching wins over split in every rectangle; control wins over batching in every rectangle.
- The campaign contains 18 timer-free qualification and 54 retained timed invocations.

### Slide 19 — Backend path and D0R5 status

- Schedule IR and bounded exact-oracle work are complete in their declared abstract scope.
- D0R3 establishes only generic 1×1 syntax compatibility for its recorded toolchain.
- D0R4 reached compiler exit zero but failed the frozen output-permission custody gate.
- D0R5 remains unfrozen with no invocation authority.
- Keep this separate from the completed M0–M3 simulator result.

---

## Glossary

- **QEq:** Charge equilibration; constrained quadratic optimization for environment-dependent atomic partial charges.
- **KKT:** Karush–Kuhn–Tucker system; the independent constrained-system oracle used to validate QEq charges.
- **PCG:** Preconditioned conjugate gradient, used for the tested symmetric positive-definite Hessians.
- **Dual RHS:** The two auxiliary systems that share the QEq Hessian but use different right-hand sides.
- **Fresh residual:** Explicitly recomputed `b − Hx`, rather than only the recursively updated residual.
- **PE:** Processing element on the WSE 2D mesh, with local compute, memory, and routing capability.
- **DSD:** Data Structure Descriptor; a CSL mechanism for expressing local data access and transfers.
- **Word-hop:** One modeled payload word traversing one declared route hop. It is a traffic metric, not latency or measured bandwidth.
- **Fabric Simulator:** Cerebras software that models WSE execution and produces functional and device-cycle observations. It runs on a CPU host but targets the WSE architecture.
- **CSL:** Cerebras Software Language.
- **ReaxFF:** Reactive force-field framework from which chemistry-derived QEq inputs were obtained.
- **SDK allreduce control:** The optimized Cerebras SDK collective used as the matched performance control.
- **Fused two-RHS PCG:** Two independent PCG recurrences sharing operator traversal and scheduling; not block-CG.

---

## What I implemented versus what I reused

### Implemented in this project

- Independent FP64 KKT oracle and dual-system reconstruction.
- Numerical contract covering fresh residuals, charge conservation, KKT error, finiteness, energy/dipole checks, and fail-closed behavior.
- Fused two-RHS PCG with independent active masks and terminal states.
- One-PE f32 WSE-targeted QEq kernel.
- Generated and ReaxFF-derived chemistry validation workflow.
- Sparse 105-PE atom-to-PE QEq implementation.
- Fixed-union sparse representation and shared two-RHS traversal.
- Exact 2D owner-word communication path.
- Split and co-packed dual-RHS transfer variants.
- Six-geometry qualification and retained-run harness.
- Schedule IR, bounded exact oracles, heuristic scheduling studies, and generic CSL backend infrastructure.
- Reproducibility, provenance, and fail-closed evidence gates.

### Reused

- Established QEq formulation and charge-constrained reconstruction.
- Established PCG mathematics.
- Existing trajectory warm-start and extrapolation concepts.
- LAMMPS/ReaxFF chemistry inputs.
- Cerebras CSL, compiler, Fabric Simulator, DSD primitives, and SDK collectives.
- SDK allreduce as the optimized control.

### Never say we invented

QEq, PCG, block iterative methods, warm-started QEq, ReaxFF, WSE hardware, Fabric Simulator, a general-purpose allreduce, or a universally optimal scheduler.

---

## Claims that are safe to make

- “The kernels target WSE-3 and were executed with SDK 2.10 Fabric Simulator.”
- “CPU code is an independent oracle; this is not a CPU or GPU performance implementation.”
- “The tested outputs passed their declared numerical and chemistry gates.”
- “The exact owner-word path reduced modeled payload word-hops by 71.056% in the complete frame-zero comparison.”
- “The exact path was 3.443% slower than the SDK control in Fabric Simulator device cycles.”
- “The completed exact path eliminates zero-filled ADD payload but still globally distributes owner words.”
- “At fixed modeled word-hops, co-packing reduced Gate D gather cycles by 16.317935% and complete-solve cycles by 4.286307%.”
- “Batching beat split exact in all six tested 105-PE geometries.”
- “SDK allreduce remained faster than batched exact in all six geometries.”
- “Predictor ranking differed between the generated and C5H12 trajectories.”
- “Payload word-hops alone did not predict cycles in these experiments.”
- “The result motivates a schedule-aware optimization objective.”

## Claims to avoid

- “We ran on a physical Cerebras chip.”
- “WaferQEq is faster than CPU, GPU, or production QEq.”
- “Exact routing or batching beats the SDK control.”
- “The exact route sends only data required by each sparse row.”
- “Traffic fell by 71%” without saying **modeled payload word-hops**.
- “Fabric Simulator cycles are physical-WSE latency.”
- “Task activation, message count, or DSD transfers are proven to be the dominant cause.”
- “Linear extrapolation is universally the best QEq predictor.”
- “The result generalizes to arbitrary chemistry, system size, or PE count.”
- “The project implements production matrix-free ReaxFF QEq or complete reactive MD.”
- “D0R4 established an authenticated target compile.”
- “D0R5 is complete.”
- “The current evidence is already a complete strong-conference paper.”

---

## Likely ParCoreLab questions

### 1. Why are there two solves in QEq?

The total-charge constraint introduces one scalar multiplier. The constrained solution can be reconstructed from an electronegativity response and a constant-vector response, both using the same Hessian.

### 2. Is this block-CG?

No. It is fused two-RHS PCG. Matrix traversal is shared, but scalar recurrences, masks, convergence decisions, and stopping states remain independent.

### 3. Why PCG instead of BiCGStab?

The tested QEq Hessians satisfy the symmetric positive-definite assumptions used by PCG. Earlier matched SPD work also showed CG using fewer cycles than BiCGStab because it required fewer SpMVs, reductions, and vector passes.

### 4. Is Fabric Simulator running on a CPU?

Yes, but it simulates WSE execution. Host wall time is excluded. Performance comparisons use device timestamp cycles from matched simulator regions.

### 5. What does one simulator cycle mean?

It is a modeled WSE timestamp-counter cycle inside a declared CSL region. It is not CPU wall time or a physical-WSE latency measurement.

### 6. How is a word-hop counted?

One declared payload word crossing one route hop. It does not include all latency effects, activations, synchronization, or physical-network behavior.

### 7. Does the exact route send only sparse-row-required data?

No. Completed M3 propagates one owner word per PE and per RHS to every PE and materializes the same 210-slot vector everywhere. It removes zero-filled ADD payload. Graph-selective row-only multicast is later source-only work without accepted timing.

### 8. Was the control comparison fair?

The numerical algorithm and scientific state were matched. The exact path replaced 43 active `gather_p` calls; nine `gather_x` operations stayed unchanged. Compared states and traces passed the declared parity and chemistry gates.

### 9. Why did the exact route lose despite 71% fewer word-hops?

The evidence shows that payload count is incomplete. Explicit routing changes schedule depth, message granularity, activations, callbacks, completion, DSD transfers, and geometry. The study has not yet isolated one dominant cause.

### 10. What does the snake experiment prove?

It holds modeled word-hops at 21,840 while changing route/schedule structure. The snake takes 25,455 cycles versus 6,888 for exact 2D, proving equal word-hops do not imply equal cycles.

### 11. What does batching change if word-hops are identical?

It co-packs the two RHS payloads, amortizing message, DSD, task, and completion structure. At Gate D it saves 4.286% of complete-solve cycles relative to split exact.

### 12. Did batching beat SDK control?

No. It beat split exact in all six geometries, but SDK control remained faster in all six.

### 13. Why does geometry matter at fixed PE count?

Reciprocal rectangles change route lengths, direction balance, schedule depth, and message organization. The current results are descriptive; they do not define a universal orientation law.

### 14. How accurate are the charges?

On C5H12, worst device-versus-LAMMPS error was about 5.89×10⁻⁵ e. CHO105 M1 had maximum charge error 7.674×10⁻⁵ e, neutrality error 1.419×10⁻⁶ e, and scaled KKT error 3.873×10⁻⁶.

### 15. Why recompute fresh residuals?

Recursive f32 residuals can accumulate drift and misclassify convergence. A fresh `b − Hx` verifies the actual residual and enables fail-closed terminal handling.

### 16. How general are the warm-start results?

Not yet general. Previous state wins on one generated 32-atom trajectory, while linear extrapolation wins on one 17-atom C5H12 trajectory.

### 17. Why only 105 atoms?

CHO105 is large enough to expose distributed sparse communication while remaining practical for exhaustive simulator validation. It is a controlled testbed, not a scaling endpoint.

### 18. Does D0R5 invalidate M0–M3?

No. D0R5 concerns a newer generic schedule-to-CSL backend and evidence-custody path. The completed solver experiments use established simulator paths.

### 19. Do we need physical WSE access now?

Not for D0R5 or broader simulator campaigns. Hardware access becomes most valuable after freezing the source, configurations, hypotheses, and measurement packet.

### 20. What could make exact/selective communication competitive?

Larger systems, graph-selective or hybrid routing, coarser messages, more co-packing, fewer activation/synchronization events, and geometry-aware scheduling are leading hypotheses for preregistered tests.

---

## How to explain the negative result without underselling it

1. Begin with the plausible hypothesis: eliminating zero-filled payload should reduce communication cost.
2. Show that the intended metric improved: modeled payload word-hops fell by 71.056%.
3. Show the end-to-end contradiction: complete-solve cycles rose by 3.443%.
4. Establish scientific parity: the result is not caused by wrong charges or failed convergence.
5. Use the equal-payload snake to show that schedule shape matters independently of word-hop count.
6. Use batching as an intervention: unchanged word-hops, but 4.286% fewer complete-solve cycles relative to split exact.
7. State the systems implication: optimize implemented task/message structure, not payload alone.
8. End with the open test: build a held-out predictive cycle model and locate the crossover for selective/hybrid communication.

**Thirty-second version:**

> “The traffic optimization succeeded: our owner-word route cut modeled payload word-hops by 71.056%. But the complete solve became 3.443% slower. Because the scientific states matched, that is a performance result, not a correctness failure. An equal-payload snake then took 3.696 times as many cycles as exact 2D, proving that word-hops alone are not a latency model. Finally, co-packing the two RHSs improved the full solve by 4.286% at fixed traffic and helped in all six geometries. The next optimization target is schedule and message organization.”

Prefer: “controlled negative result,” “the traffic optimization succeeded; the latency model was incomplete,” and “fixed-traffic batching recovered part of the deficit.”

Avoid: “exact routing failed,” “overhead probably caused it,” or any statement claiming that one cause has been isolated.

---

## Exact numerical ledger

### Platform

- SDK 2.10.0; WSE-3 target; f32 solver arithmetic.
- Performance metric: WSE-3 Fabric Simulator device cycles.

### Generated 32-atom, 16-frame trajectory

- Frames 1–15 steady totals.
- Cold: 60 updates; 5,669,235 cycles.
- Previous: 2 updates; 2,185,964 cycles; 2.593471× versus cold.
- Linear: 12 updates; 3,067,672 cycles; 1.848058×.

### Real C5H12, 17 atoms, 16 frames

- Cold: 340 updates; 7,499,771 cycles.
- Previous: 171 updates; 4,134,454 cycles; 1.813969×.
- Linear: 108 updates; 2,916,099 cycles; 2.571851×.
- LAMMPS versus FP64 KKT source agreement: approximately 4.36×10⁻¹⁴ e.
- Worst device-versus-LAMMPS error: 5.88816×10⁻⁵ e.

### CHO105

- H60/C25/O20; 105 atoms/PEs; baseline 15×7.
- Fixed-union/intersection off-diagonal entries: 2,074/2,061.
- Frame-zero entries: 2,067; maximum union degree: 66.
- M0: 9,864 cycles; ordered-host error 0.
- M1: 43 synchronized updates; RHS stops 41/43; refreshes 6/7; 1,185,126 cycles.
- M1 max charge error: 7.67404×10⁻⁵ e; neutrality: 1.41934×10⁻⁶ e; scaled KKT: 3.87287×10⁻⁶.
- M2: 331 synchronized updates; RHS totals 330/313; refreshes 60/50; 9,548,166 cycles.

### Central Gate C comparison

- Control cycles: 1,196,301.
- Exact cycles: 1,237,495.
- Difference: +41,194; +3.4434478%.
- Control/exact gather cycles: 255,162/295,883; difference +40,721.
- Difference outside gather envelopes: +473.
- Control/exact word-hops: 13,343,702/3,862,202.
- Reduction: 9,481,500; 71.0559933%.
- Replaced `gather_p`: 43; unchanged `gather_x`: 9.

### Exchange-only and snake

- Control: 242,340 word-hops; 5,894 cycles.
- Exact 2D: 21,840 word-hops; 6,888 cycles.
- Word-hop reduction: 90.987868%; exact cycle penalty +994.
- Snake: 21,840 word-hops; 25,455 cycles; 3.695557× exact-2D cycles.

### Gate D batching baseline

- Split/batched gather: 316,480/264,837; saving 51,643; 16.317935%.
- Split/batched solve: 1,258,006/1,204,084; saving 53,922; 4.286307%.
- Batched minus matched SDK control: +7,869 full-solve cycles.

### Gate E-A geometry campaign

| Rectangle | Gather B−S | Solve B−S | Solve B−C | Exact hop cut |
|---|---:|---:|---:|---:|
| 3×35 | −37.231% | −16.374% | +125,766 | 74.813% |
| 35×3 | −3.205% | −0.947% | +2,550 | 74.813% |
| 5×21 | −34.813% | −12.597% | +66,351 | 72.912% |
| 21×5 | −9.379% | −2.528% | +1,326 | 72.912% |
| 7×15 | −31.778% | −9.968% | +38,097 | 71.817% |
| 15×7 | −16.318% | −4.359% | +9,150 | 72.757% |

- Qualification invocations: 18; retained timed invocations: 54.
- Batching wins over split: 6/6; SDK control wins over batched: 6/6.

### Last recorded D0R5 status

- 60 passed, 14 failed, 5 skipped; eight files requiring formatting.
- This count is from the last recorded 3 August research-history audit, not a freshly retained log.
- D0R5 compiler/runtime/simulator/hardware invocations: 0.

---

## Final pre-talk checklist

- State “Fabric Simulator” and “no physical WSE measurement” in the first minute.
- Define QEq before presenting the two-system formulation.
- Define PE before atom-to-PE language.
- Say **fused two-RHS PCG**, never block-CG.
- Distinguish single-PE trajectories from the 105-PE CHO105 experiment.
- Say **modeled payload word-hops**, not simply traffic.
- Label every timing as WSE-3 Fabric Simulator device cycles.
- Verify the headline values: −71.056% word-hops and +3.443% cycles.
- State that 43 `gather_p` calls changed and nine `gather_x` calls did not.
- Describe M3 exact as an owner-word allgather/store, not sparse-row-only delivery.
- State both six-geometry outcomes: batching beats split 6/6; SDK beats batching 6/6.
- Keep Gate D and Gate E-A 15×7 numbers separate.
- Present latency contributors as hypotheses, not isolated causes.
- Do not generalize predictor rankings beyond the two trajectories.
- Do not imply reactions, production ReaxFF MD, matrix-free completion, CPU/GPU speedup, or scaling.
- Keep D0R5 to one concise status statement in the main talk.
- End on the research implication and the next falsifiable campaign, not on an unsupported speedup claim.

