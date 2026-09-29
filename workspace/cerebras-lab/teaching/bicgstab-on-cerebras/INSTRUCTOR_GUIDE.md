# Instructor guide

## Teaching stance

Assume the learner knows nothing. Do not treat that as a limitation; it gives
you permission to build one coherent mental model instead of repairing a pile
of disconnected terms.

Use this sequence for every important idea:

```text
plain language → tiny numbers → formula → parallel version → exact source → evidence
```

Never introduce distributed allreduce before the learner can calculate one dot
product. Never introduce BiCGStab pseudocode before the learner understands
residual, SpMV, AXPY, and dot.

## Learning contract

At the start, tell the learner:

- You are not expected to memorize formulas on first sight.
- You will predict before answers are revealed.
- Every symbol must acquire a meaning in words.
- Temporary mistakes are classified and repaired, not penalized.
- A topic is mastered only when you can explain, execute, and transfer it.
- You may ask for `hint`, `another example`, `slow down`, or `show source` at
  any time.

## Course outcomes

By the end, the learner should independently explain the complete chain:

```text
7-point stencil → sparse operator → BiCGStab recurrence
→ local kernels → neighbor exchange/global allreduce
→ SDK functions → convergence/accuracy/timing evidence
```

They must also state two nuanced conclusions correctly:

1. The collective is one allreduce across the full PE rectangle.
2. The two official-driver matrices are SPD, but the dedicated third matrix is
   genuinely nonsymmetric and successfully exercises BiCGStab's broader matrix
   class.

## Slide deck map

The slide deck follows this sequence:

| Slides | Topic | Companion material |
|---|---|---|
| 1–3 | destination, outcomes, course map | Student Guide 0–1 |
| 4–6 | `Ax=b`, residual/error, norms/`xi` | Guide 2–3; Lab 1 |
| 7–10 | sparsity, stencil, SpMV, AXPY, dot, allreduce | Guide 4–6; Lab 2 |
| 11–15 | Krylov intuition, SPD, CG, solver comparison, benchmark nuance | Guide 7–9; Lab 3 |
| 16–21 | variables, recurrence, worked iteration, costs, breakdown | Guide 10–11; Lab 4 |
| 22–25 | PE mapping, stencil traffic, allreduce route, verdict | Guide 12–13; Lab 5 |
| 26–27 | code architecture and execution timeline | Code Walkthrough; Lab 6 |
| 28–32 | configurations, numerical results, timing, claims | Results Interpretation; Lab 7 |
| 33–34 | capstone and teach-back | Lab 8; Exercises |

The deck is a visual spine. Do not read it aloud. Calculations happen on paper
or a shared editor, and source evidence happens in the real files.

## Full delivery plan

### Session 0 — diagnostic and mental map

**Goal:** learner can state the destination without understanding every term.

1. Show slide 1 and ask: “What part of this title is unfamiliar?”
2. Use slides 2–3 to describe the complete chain in five sentences.
3. Administer Lab 0 without correcting during the attempt.
4. Classify gaps: notation, algebra, concept, systems, terminal.
5. End with: “A large equation becomes four small kernels distributed across
   many PEs.”

Do not front-load definitions. The mental map is a set of hooks for later
details.

### Session 1 — linear algebra from zero

**Slides:** 4–6  
**Guide:** 1–3  
**Lab:** 1

Demonstrate matrix-vector multiplication as weighted row sums. Ask the learner
to predict output shape before arithmetic. Introduce residual as “plug the guess
back into the equation and measure what remains.”

Use separate colors for:

- current approximation `x`;
- residual `r=b-A*x`; and
- forward error `e=x*-x`.

Key prompt: “Which of residual and error can we compute on a real unknown
problem?”

When introducing `xi`, physically write:

```text
xi = r·r = ||r||2^2
sqrt(xi) = ||r||2
```

Ask the learner to correct a deliberately wrong statement: “`xi` is the L2
norm.”

### Session 2 — sparse kernels

**Slides:** 7–10  
**Guide:** 4–6  
**Lab:** 2

Start with a dense matrix containing zeros. Cross out useless multiplications.
Then draw one center point and six neighbors before using the phrase “7-point
stencil.”

Run the four stations. After each station, require this sentence pattern:

```text
The input is ____. The output is ____. On many PEs, ____ is local and ____
requires communication.
```

For allreduce, use six physical tokens on a 2 × 3 drawing. Do not yet show the
SDK route; first establish why every PE needs the same global dot result.

### Session 3 — Krylov and CG

**Slides:** 11–15  
**Guide:** 7–9  
**Lab:** 3

Explain Krylov without powers first: “Each time we apply `A`, we learn a new
direction from the same initial mismatch.” Then show the span notation.

For SPD, teach both words and tests:

```text
symmetry: A=A^T
positive energy: z^T A z>0 for nonzero z
```

Work the 2 × 2 CG example. Label its one SpMV and two dot reductions per
iteration. Avoid claiming ordinary residual monotonicity; the clean result is
the exact-arithmetic A-norm error property.

On the solver-comparison slide, ask learners to choose before revealing.

Then deliver the benchmark nuance explicitly:

> The algorithm is general, but data decides which matrix class a run tests.
> The official coefficient generator makes an SPD operator, so CG would also
> be valid for the two baselines. The dedicated unequal-neighbor driver creates
> a genuinely nonsymmetric third case.

This prevents the most subtle error in the session.

### Session 4 — BiCGStab

**Slides:** 16–21  
**Guide:** 9–11  
**Lab:** 4

Introduce variables in groups:

- state: `x`, `r`, `r_hat`, `p`;
- matrix actions: `v=A*p`, `t=A*s`;
- first correction: `alpha`, `s`;
- stabilization: `omega`;
- recurrence coupling: `rho`, `beta`.

Do not reveal the whole recurrence at once. Build this narrative:

1. Try a search correction.
2. Measure the intermediate residual `s`.
3. Apply the matrix again to learn how to smooth `s`.
4. Choose `omega` by a one-dimensional least-squares minimization.
5. Retain useful previous direction information with `beta`.

During Lab 4, use a state table. Ask “kernel type?” on every row. Pause after
`s`; let the learner predict why another SpMV might help.

Finish with breakdown. Make clear that “Stab” is not a safety guarantee and the
SDK path is educational/benchmark code rather than production-hardened.

### Session 5 — distributed Cerebras execution

**Slides:** 22–25  
**Guide:** 12–13  
**Lab:** 5

Draw three axes and then collapse x-y onto the PE rectangle while keeping z
inside each PE. Repeat:

```text
physical PE coordinate ≠ local z coordinate
```

For SpMV, ask which stencil directions stay local and which cross PE
boundaries.

For allreduce, require the learner to move six number cards through all four
phases. Ask at each phase who owns the complete result.

Final statement must be exact:

> Rows and the last column are routes inside one full-rectangle allreduce. The
> collective is not row-only, column-only, or square-only.

Use the 4 × 6 run as runtime evidence only after the route is understood from
source.

### Session 6 — code walkthrough

**Slides:** 26–27  
**Guide:** Code Walkthrough  
**Lab:** 6

Open files in this order:

1. `run.py` coefficient generator and loop.
2. `src/kernel.csl` initialization and iteration phases.
3. `src/blas.csl` local dot.
4. `src/layout.csl` shared width and height.
5. `allreduce/pe.csl` state sequence.
6. `run.py` validation/timing.

Require filename, function/line, and paraphrase for each claim. If a learner
copies code without explaining it, ask: “What data exists before and after this
line?”

At the end, derive `13 SpMVs`, `36 FMAC passes`, and `31 solver allreduces` for
six iterations.

### Session 7 — experiment and interpretation

**Slides:** 28–33  
**Guide:** Results Interpretation  
**Lab:** 7

Ask for predictions before showing results:

- unknowns and nnz;
- expected topology outcome;
- whether wall time and device time match; and
- whether the pair forms a scaling study.

When results appear, interpret in this order:

1. configuration;
2. stopping rule and iteration count;
3. recursive `xi` and `sqrt(xi)`;
4. independent L∞ residual/backward error;
5. host/WSE discrepancy;
6. cycles and device time;
7. wall time;
8. scope and limitations.

Then use slide 33 to close the matrix-class gap: verify `A != A^T`, explain
why the symmetric part was held fixed, and distinguish the recursive stopping
quantity from the freshly recomputed relative residual.

This order prevents performance excitement from obscuring correctness.

### Capstone

**Slides:** 34  
**Lab:** 8

Approve a plan only when one main variable is isolated. Require three timing
repetitions. The final teach-back must connect math, kernels, communication,
source, and measurement.

## Demonstration scripts

### Plain-language opening

> We have a very large set of coupled equations. The matrix is mostly empty
> because each grid point talks only to nearby points. Instead of inverting the
> matrix, BiCGStab repeatedly multiplies by it, updates vectors, and calculates
> a few global scalars. Cerebras spreads the vectors across a PE rectangle, so
> local math is easy but every dot product must be combined across the whole
> rectangle. Our job is to understand every step and then prove it with source
> and measurements.

### CG versus BiCGStab explanation

> CG is the elegant cheaper choice when the matrix is symmetric positive
> definite. BiCGStab keeps a short recurrence for general nonsymmetric systems,
> but pays for two matrix-vector products and more reductions and can break
> down. The solver name tells us capability; the generated coefficients tell us
> which capability a particular experiment actually exercises.

### Collective explanation

> Every PE first contributes a local dot. Each row accumulates eastward, the
> last column combines those row totals southward, and the bottom-right global
> value is broadcast back up and west. Row and column are phases in one
> allreduce over every PE in the rectangle.

### Timing explanation

> The WSE counters measure roughly 80–91 microseconds for the host-driven
> solver region. The roughly 22–23 second command also includes compilation, simulator
> startup, transfers, validation, and logs. Both values are correct because
> they time different scopes.

## Misconception repair table

| Learner statement | Repair prompt |
|---|---|
| “Sparse means small.” | “Could a billion-row matrix have only seven entries per row?” |
| “SpMV is a dot.” | “How many outputs does each produce?” |
| “`xi` is residual L2.” | “What operation turns a squared norm into a norm?” |
| “Residual equals error.” | “Can you compute `x*-x` if `x*` is unknown?” |
| “Symmetric means CG works.” | “What second property keeps `p^TAp` positive?” |
| “Benchmark name means matrix is nonsymmetric.” | “What coefficients does `run.py` actually build?” |
| “Stabilized means monotonic.” | “Which denominators can still become tiny?” |
| “The collective is per row.” | “Where are row sums combined, and who receives the result?” |
| “The grid must be square.” | “What happened in the successful 4 × 6 run?” |
| “24 seconds is WSE time.” | “Which line reports cycles and microseconds?” |
| “Two runs prove scaling.” | “Which variables changed simultaneously?” |

## Error-directed feedback

Classify substantive mistakes before responding:

- **Arithmetic:** calculation or sign error. Give a nearby one-line retry.
- **Notation:** variable identity or indexing. Return to the state table.
- **Concept:** residual/error, SPD, or allreduce scope. Use a picture and a new
  example.
- **Method choice:** solver inconsistent with matrix properties. Ask for the
  property test first.
- **Implementation:** source/operation mismatch. Ask for before/after data and
  function evidence.
- **Experiment:** timing scope or uncontrolled variables. Rewrite the claim and
  list confounders.

Do not repeat an entire lesson for one algebra slip. Do not dismiss a structural
misconception as “just arithmetic.”

## Retrieval question bank

Use five per session, one at a time:

1. What is observable: residual or exact error?
2. Why does `sqrt(xi)` appear?
3. Name the seven stencil positions.
4. What does AXPY stand for algebraically?
5. What are the local and global stages of a dot product?
6. What two properties make a matrix SPD?
7. How many SpMVs does conventional CG use per iteration?
8. Where are BiCGStab's two SpMVs?
9. What does `omega` minimize?
10. Name two BiCGStab breakdown denominators.
11. What coordinate is local inside one PE?
12. Which PE first owns the full allreduce result?
13. Why is a row reduction not a row-scoped result?
14. What code proves width and height are independent?
15. Which residual is freshly recomputed by the driver?
16. What does host/WSE discrepancy measure?
17. Why can CG solve the two baseline matrices, and why does that argument not
    apply to the dedicated third matrix?
18. What are the six-iteration operation counts?
19. Why do microseconds and seconds coexist in one report?
20. What would make the next experiment controlled?

## Live-run protocol

Before a live remote demonstration:

1. Verify the machine, SDK environment, repository, and simulator outside class.
2. Keep a saved successful log ready; remote startup should not consume the
   lesson if infrastructure fails.
3. Show `cases.tsv` and ask for predictions.
4. Run `validate_setup.py` before any compile/run.
5. Start one case, narrating command, configuration, and expected evidence.
6. While it runs, revisit the operation timeline rather than waiting silently.
7. Read the raw log before the generated summary.
8. Show how the summary values trace back to raw evidence.

If infrastructure fails, teach the diagnostic layer honestly and continue with
the recorded logs. Do not call a setup failure “non-convergence.”

## Security and communication rules

- Never display or distribute private-key contents.
- Never commit a `.pem` file.
- Redact tokens and machine-specific secrets from screenshots/logs.
- Keep external communication outside the teaching workflow unless the user
  explicitly requests it.
- Preserve the original raw result directories.

## Exit tickets

At the end of each session, ask the learner to write:

1. one concept they can explain;
2. one operation they can calculate;
3. one source location they can identify;
4. one remaining uncertainty; and
5. confidence from 1–5.

Use the uncertainty to choose the next session's first retrieval prompt.

## Final oral assessment

The learner passes when they can answer without notes:

1. What problem does BiCGStab solve?
2. Why not use CG for every matrix?
3. What matrix classes did our actual runs use, and which driver produced each?
4. Where are the two SpMVs and six vector passes?
5. Why are there five global reductions?
6. Does the collective cover rows, columns, or the full rectangle?
7. What do `xi`, backward error, and host/WSE discrepancy each mean?
8. Why is wall time not device time?
9. What do the two baselines establish, and what does the third run add?
10. What controlled experiment should come next?
