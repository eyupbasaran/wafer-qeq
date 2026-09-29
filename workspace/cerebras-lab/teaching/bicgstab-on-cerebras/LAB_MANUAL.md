# Lab manual

## How to use this manual

Complete Labs 0–6 without the remote machine. Lab 7 is the reproducibility lab
and can be performed later on the running SDK machine. Lab 8 is the capstone.

For every terminal lab:

- read a command before running it;
- work only in the named experiment directory;
- never commit or paste a `.pem` key, credential, token, or private environment
  value into logs or teaching artifacts;
- preserve raw stdout/stderr and the exact command;
- do not delete failed runs—they are useful diagnostic evidence; and
- distinguish a setup failure from a numerical solver failure.

The experiment directory is:

```text
experiments/007_official_bicgstab_f32
```

## Lab 0 — zero-knowledge diagnostic

**Time:** 10–15 minutes  
**Purpose:** decide where to slow down; this is ungraded.

Answer without searching:

1. What is a scalar, vector, and matrix?
2. In `A*x=b`, which object is unknown?
3. What does a matrix-vector product produce?
4. What might “sparse” mean?
5. Is a residual the same as solution error?
6. What does a dot product produce?
7. What does PE stand for?
8. What might a collective operation do?
9. What does “converged” mean to you?
10. Which terminal tasks have you performed before?

**Checkpoint:** write three terms that require extra attention. There is no pass
or fail.

---

## Lab 1 — linear systems, residuals, and norms

**Time:** 30–40 minutes  
**Materials:** paper or a text editor.

Given:

```text
    [ 4  0 -1]       [ 2]       [ 6]
A = [ 0  3  2],  x = [-1],  b = [ 2]
    [-1  0  5]       [ 3]       [12]
```

### Tasks

1. Compute `A*x` one row at a time.
2. Compute `r=b-A*x`.
3. Compute `||r||1`, `||r||2`, and `||r||inf`.
4. Count `nnz(A)`.
5. State why the residual is observable but forward error usually is not.
6. If `xi=r·r`, compute `xi` and `sqrt(xi)`.

### Expected checkpoint

Your residual is `[1,-1,-1]^T`; `xi=3`; `sqrt(xi)=sqrt(3)`. If those are not
your values, identify whether the mistake is a matrix row, a sign in
subtraction, or a norm definition before continuing.

### Transfer question

Can a small residual coexist with a noticeable solution error? Explain the role
of conditioning in one sentence.

---

## Lab 2 — four kernel stations

**Time:** 45–60 minutes

### Station A: AXPY

For `alpha=2`, `x=[1,-2,3]^T`, and `y=[4,1,-1]^T`, compute:

```text
y ← alpha*x + y
```

Then rewrite each as one or two AXPY-style operations:

```text
s = r-alpha*v
x = x+alpha*p+omega*s
p = r+beta*(p-omega*v)
```

### Station B: dot product

Compute:

```text
[1,-2,3]·[4,1,-1]
```

Explain why this produces one scalar and why a distributed version needs a
global sum.

### Station C: SpMV

Using the matrix from Lab 1, circle only nonzero entries. Trace which vector
entries contribute to each output row. Compare six sparse multiplications with
nine dense matrix positions.

### Station D: reduce versus allreduce

PEs hold `[3,5,7,9]`.

1. What does ADD reduce produce, and where?
2. What does ADD allreduce produce, and where?
3. Why does every BiCGStab PE need the result?

### Pass condition

Explain all four kernels without saying only “it does some math.” For each,
state its input, output, and whether communication is local, neighbor-only, or
global.

---

## Lab 3 — solver selection and CG trace

**Time:** 45–60 minutes

### Part A: classify matrices

Choose a first solver candidate and explain why:

| Property | Candidate choices |
|---|---|
| Symmetric positive definite | CG, MINRES, GMRES, BiCGStab |
| Symmetric indefinite | CG, MINRES, GMRES, BiCGStab |
| General nonsymmetric, memory constrained | CG, MINRES, GMRES, BiCGStab |
| General nonsymmetric, robust residual minimization and memory available | CG, MINRES, GMRES, BiCGStab |

### Part B: CG by hand

Use:

```text
    [4 1]       [1]
A = [1 3],  b = [2],  x0=0
```

Follow:

```text
r0=b-A*x0
p0=r0
q0=A*p0
alpha0=(r0·r0)/(p0·q0)
x1=x0+alpha0*p0
r1=r0-alpha0*q0
beta0=(r1·r1)/(r0·r0)
p1=r1+beta0*p0
```

Continue one more iteration and verify the exact solution in exact arithmetic.
Label every SpMV, dot, and AXPY.

### Part C: inspect the SDK matrix property

Open `sdk-examples-v2.10.0/benchmarks/bicgstab/run.py` around lines 311–325.
Answer:

1. Are west/east, north/south, and top/bottom coefficients paired?
2. What is the center coefficient?
3. Is the generated matrix for the two official-driver baselines SPD or
   genuinely nonsymmetric?
4. Would CG be mathematically valid for those baseline runs?

### Pass condition

State: “The two official-driver baselines are SPD, while the dedicated
unequal-neighbor case is genuinely nonsymmetric; BiCGStab supports both.”

---

## Lab 4 — one complete BiCGStab iteration

**Time:** 60–75 minutes

Use the nonsymmetric teaching example:

```text
    [4 1]       [1]
A = [2 3],  b = [2],  x0=0
```

Set `r_hat=r=p=b` and `rho=r_hat·r`.

Complete this table before opening the solutions:

| Quantity | Formula | Numeric result | Kernel type |
|---|---|---|---|
| `rho` | `r_hat·r` | | |
| `v` | `A*p` | | |
| `alpha` | `rho/(r_hat·v)` | | |
| `s` | `r-alpha*v` | | |
| `t` | `A*s` | | |
| `omega` | `(t·s)/(t·t)` | | |
| `x1` | `x0+alpha*p+omega*s` | | |
| `r1` | `s-omega*t` | | |
| `rho_new` | `r_hat·r1` | | |
| `beta` | `(rho_new/rho)*(alpha/omega)` | | |

### Verification

Independently compute `b-A*x1` and confirm it equals `r1`. Compare `r1` with
the solution error `x*-x1`, where `x*=[0.1,0.6]^T`.

### Pass condition

Explain in words:

- why `v` and `t` require two SpMVs;
- what the intermediate residual `s` represents;
- how `omega` stabilizes the step; and
- why its dot products become global on a distributed vector.

---

## Lab 5 — trace the actual full-grid allreduce

**Time:** 30–40 minutes

Draw a 2 × 3 PE rectangle with local values:

```text
1   2   3
4   5   6
```

Use four colors or four copies of the diagram.

1. Reduce west-to-east in both rows.
2. Reduce north-to-south in the last column.
3. Broadcast upward in the last column.
4. Broadcast westward across both rows.

### Questions

1. What do the rightmost PEs hold after phase 1?
2. Which PE first holds the global result?
3. What does every PE hold after phase 4?
4. What would a row-only implementation produce?
5. Does any step require width to equal height?
6. What changes when the grid is 4 × 6?

### Source confirmation

Locate:

- `benchmark-libs/allreduce/pe.csl:25–37` for the phase description;
- `pe.csl:255–268` for the state sequence; and
- `bicgstab/src/layout.csl:76–80` for full `width` and `height`.

### Pass condition

Every PE finishes with `21`, and your conclusion explicitly says “one
allreduce over the full rectangle.”

---

## Lab 6 — source scavenger hunt

**Time:** 60–75 minutes  
**Output:** a three-column evidence table: formula, source location, paraphrase.

Find all of the following:

1. test coefficient generation and its matrix property;
2. host CSR construction;
3. local DSD length setup;
4. initial `A*x0`;
5. residual formation and first `r·r` allreduce;
6. `v=A*p`;
7. `r_hat·v` and its allreduce;
8. `s=r-alpha*v`;
9. `t=A*s`;
10. separate `t·s` and `t·t` allreduces;
11. two `x` FMAC passes and the `r` pass;
12. `r_hat·r` allreduce;
13. two `p` FMAC passes;
14. `r·r` allreduce;
15. host convergence loop and D2H `xi` copy;
16. local dot implementation;
17. full-rectangle dimensions and allreduce phase states;
18. recursive L2 print, host/WSE discrepancy, and independently recomputed L∞
    backward error;
19. timing start/end; and
20. the separate device-resident implementation.

### Operation-count challenge

Using source evidence, derive counts for one completed iteration and for six
iterations including initialization.

### Pass condition

Every claim includes a filename, line/function, and plain-language paraphrase.
Copying a code line without explaining it does not pass.

---

## Lab 7 — reproduce the prepared SDK experiment

**Time:** 45–90 minutes plus environment startup  
**Requires:** the configured Linux SDK machine.

### Part A: inspect before running

On the remote repository:

```bash
cd ~/cerebras-lab/experiments/007_official_bicgstab_f32
sed -n '1,20p' cases.tsv
python3 validate_setup.py
```

If the remote repository lives elsewhere, locate its checked-out experiment
directory first. Do not guess destructive paths.

Predict:

- unknown count and nnz for both cases;
- whether each is square or rectangular;
- whether wall time should match device time; and
- why the pair is not a clean scaling study.

### Part B: stage sources if needed

```bash
chmod +x setup_remote.sh run_case.sh run_all.sh
./setup_remote.sh
```

This verifies the SDK environment and stages the official example and its
dependencies. It does not start the numerical runs.

### Part C: run

Both cases:

```bash
./run_all.sh
```

Or one named case:

```bash
./run_case.sh square_5x5_z5 5 5 5 5 20 1
```

### Part D: validate evidence

```bash
python3 summarize_results.py
sed -n '1,200p' results/summary.md
```

For each successful timestamped result directory, verify:

- command and metadata exist;
- exit status is zero;
- the raw log contains `SUCCESS!`;
- `k < max_iterations`;
- `xi <= tol^2`;
- `sqrt(xi)` matches the printed recursive L2 value;
- the independently recomputed L∞ residual/backward error is present;
- host/WSE discrepancy is present; and
- cycles, device microseconds, and wall seconds are separately labeled.

### Failure triage

| Symptom | First checks |
|---|---|
| SSH permission denied | correct user/key/IP; key permissions; never upload key into repo |
| Compiler cannot see source | compile from the repository/benchmark root visible in the SDK container |
| Square works, rectangle hangs | width/height propagation and allreduce route phases |
| Residual rises once | inspect history; BiCGStab is not monotonic |
| NaN/Inf | tiny denominators, invalid coefficients, data transfer/layout |
| `SUCCESS!` but 24 s elapsed | compare wall time with WSE cycles/microseconds |
| Rows agree internally but disagree across rows | missing column reduction or broadcast |
| `xi` “disagrees” with L2 | compare `sqrt(xi)`, not `xi`; consider recursive drift |

### Pass condition

Produce a two-row result table with raw-log paths and a paragraph that states
the full-rectangle conclusion and the timing-scope distinction.

---

## Lab 8 — capstone: reproduce or extend the third experiment

**Time:** 2–3 hours including repetitions  
**Deliverable:** reproducible mini-report and three-minute teach-back.

### Choose one controlled question

1. **Aspect ratio:** same PE count and local z, different rectangle shapes.
2. **Local work:** same PE rectangle, vary `zDim`.
3. **Tolerance:** same problem, change relative tolerance if the driver is
   safely parameterized.
4. **Solver:** compare CG and BiCGStab on the same SPD operator.
5. **Matrix class:** reproduce the validated nonsymmetric stencil, or vary its
   asymmetry strength while preserving a well-posed system.

### Required plan

```text
Question:
Hypothesis:
Independent variable:
Controlled variables:
Configurations:
Repetitions (minimum 3 for timing):
Expected convergence behavior:
Expected communication effect:
Metrics:
Failure criteria:
Raw evidence location:
```

### Required report

1. Objective and hypothesis.
2. Matrix property and configuration.
3. Exact reproducible command.
4. SDK/build/driver/timing boundary.
5. Convergence, iterations, `xi`, `sqrt(xi)`, recomputed residual, backward
   error, and reference discrepancy.
6. Cycles, device time, wall time, repetitions, and variability.
7. Collective-topology implication.
8. Confounders and limitations.
9. Next experiment.

### Rubric

| Dimension | Points |
|---|---:|
| Linear algebra and solver correctness | 20 |
| Source-backed kernel mapping | 20 |
| Full-grid collective explanation | 20 |
| Reproducibility and controls | 15 |
| Correct numerical/timing interpretation | 15 |
| Failure awareness and limitations | 5 |
| Beginner-friendly teach-back | 5 |

Pass at 75/100 with no critical misconception.
