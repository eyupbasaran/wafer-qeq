# Session plan

## Recommended full course

The full course uses eight 90-minute sessions plus a 2–3 hour capstone. Each
session follows the same rhythm: retrieve, build intuition, work an example,
apply it to the SDK, check understanding, and record one unresolved question.

| Session | Focus | Learner product | Reading / lab |
|---|---|---|---|
| 0 | Diagnostic and course map | Baseline knowledge map | Guide 0–1; Lab 0 |
| 1 | Vectors, matrices, `Ax=b`, residuals, norms, sparsity | Hand-computed residual worksheet | Guide 2–4; Lab 1 |
| 2 | SpMV, AXPY, dot products, reductions, allreduce | Four-kernel worksheet | Guide 5–6; Lab 2 |
| 3 | Iterative methods, Krylov spaces, CG, matrix properties | Solver-selection decision table | Guide 7–8; Lab 3 |
| 4 | BiCGStab intuition and recurrence | One full hand-worked iteration | Guide 9–10; Lab 4 |
| 5 | Parallel decomposition and PE-grid collectives | Annotated 2 × 3 allreduce trace | Guide 11; Lab 5 |
| 6 | Exact SDK implementation | Formula-to-source evidence table | Guide 12; Lab 6 |
| 7 | Experiment execution and results | Reproducible two-case results memo | Guide 13–15; Lab 7 |
| Capstone | Reproduce or extend the nonsymmetric experiment and teach it back | Reproducible mini-report and 3-minute explanation | Lab 8; exercises |

### Standard 90-minute lesson rhythm

| Segment | Time | Activity |
|---|---:|---|
| Retrieval | 8 min | Answer 3–5 prior questions without notes |
| Mental model | 12 min | One diagram and one plain-language explanation |
| Guided derivation | 20 min | Instructor models every decision |
| Faded example | 15 min | Learner supplies missing steps |
| Independent transfer | 20 min | New calculation, source trace, or diagnosis |
| Feedback and repair | 10 min | Classify and retry mistakes |
| Exit ticket | 5 min | Explain, execute, and transfer in one sentence each |

## One-day workshop

| Time | Block | Outcome |
|---|---|---|
| 09:00–09:30 | Why solve `Ax=b`? | Understand the destination and vocabulary |
| 09:30–10:20 | Sparse linear algebra kernels | Calculate SpMV, AXPY, and dot |
| 10:20–10:35 | Break | — |
| 10:35–11:25 | CG versus BiCGStab | Choose a solver from matrix properties |
| 11:25–12:20 | BiCGStab by hand | Trace one complete iteration |
| 12:20–13:10 | Lunch | — |
| 13:10–14:00 | PEs and global reductions | Explain the full rectangular allreduce |
| 14:00–14:50 | Source walkthrough | Locate every numerical component |
| 14:50–15:05 | Break | — |
| 15:05–16:05 | Experiment lab | Run or inspect both prepared cases |
| 16:05–16:40 | Results and timing | Interpret convergence and runtime correctly |
| 16:40–17:00 | Teach-back and next experiment | State the conclusion and capstone hypothesis |

## 90-minute orientation

This route provides a map, not mastery.

1. `Ax=b`, residual, sparse matrix, and stencil — 15 min.
2. SpMV, AXPY, dot, and allreduce — 15 min.
3. Why CG and BiCGStab are different — 15 min.
4. BiCGStab's iteration as a dataflow — 20 min.
5. The rectangle-wide PE collective — 10 min.
6. Our two runs and what their numbers mean — 10 min.
7. Five-question exit check — 5 min.

## Mastery gates

Move forward only when the learner can do all three:

1. **Explain:** define the idea in plain language.
2. **Execute:** perform a representative calculation or source trace.
3. **Transfer:** recognize when the idea applies and diagnose a nearby case.

Recommended threshold: four correct answers out of five, with no critical
misconception. Critical misconceptions are:

- CG is valid for every matrix.
- A residual is the same as solution error.
- `xi` is the residual norm rather than its square.
- the allreduce is row-only, column-only, or square-only.
- wall time is the WSE kernel runtime.
- a `SUCCESS!` marker alone is sufficient experimental evidence.

## Before the first session

Instructor preparation:

- open the slide deck and this session plan;
- verify the experiment files with `validate_setup.py`;
- keep the SDK Python and CSL source available for Session 6;
- print or copy the cheat sheet, exercises, and blank result table;
- decide whether the remote run will be live or demonstrated from saved logs;
- do not expose credentials, private keys, or machine-specific secrets in
  teaching materials or screenshots.

Learner preparation: none. Terminal experience is helpful only for Sessions 6
and 7, and the lab manual explains every command.

## Assessment plan

| Check | When | Evidence |
|---|---|---|
| Diagnostic | Session 0 | No-grade baseline |
| Kernel check | Session 2 | Correct SpMV/AXPY/dot/allreduce work |
| Solver-choice check | Session 3 | Correct method and reason |
| Recurrence check | Session 4 | Complete BiCGStab state table |
| Topology check | Session 5 | Full-grid allreduce trace |
| Implementation check | Session 6 | Filename, line, and paraphrase |
| Results memo | Session 7 | Correct convergence and timing interpretation |
| Capstone | End | Third experiment, limitations, and teach-back |

## Spaced-retrieval schedule

- Immediately after a session: five-minute exit ticket.
- The next day: answer five prompts without notes.
- One week later: redo one calculation and one source trace.
- At the capstone: explain the entire path from `Ax=b` to the reported runtime
  without slides.
