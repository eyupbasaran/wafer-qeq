# CG versus BiCGStab on the same SPD systems

This experiment compares the Cerebras SDK 2.10.0 host-driven Conjugate
Gradient benchmark with the two recorded host-driven BiCGStab SPD baselines.
The comparison uses the same matrix, right-hand side, initial guess, precision,
stopping rule, maximum iteration count, PE rectangle, local vector length,
stencil implementation, allreduce implementation, architecture, and timing
method.

The stock SDK CG example is **not** directly comparable: it uses a constant
center coefficient of `6` and a normalized nonzero initial guess. A guarded
generator derives `run_spd_comparison.py` from the official CG `run.py` and
changes only these host inputs:

- initial guess: `x0 = 0`;
- center coefficient: `6+j`, matching the BiCGStab baselines.

The official CG CSL kernels are copied without modification. The generated
driver records its source/output hashes and fails if any expected source anchor
is absent.

## Controlled cases

| Case | PE rectangle | Local z | Matrix order | Nonzeros | Maximum iterations |
|---|---:|---:|---:|---:|---:|
| `square_5x5_z5` | 5 x 5 | 5 | 125 | 725 | 20 |
| `rectangle_4x6_z8` | 4 x 6 | 8 | 192 | 1,136 | 20 |

For both solvers, `b = arange(N)+1`, arithmetic is f32, and
`tol = 1e-3 * ||b||2`. Convergence occurs at the first iteration whose
recursive squared residual is no greater than `tol^2`.

## Prepare and run on the configured remote host

```bash
cd ~/cerebras-lab/experiments/008_cg_vs_bicgstab_spd
chmod +x setup_remote.sh run_case.sh run_all.sh
./setup_remote.sh
./run_all.sh
```

`setup_remote.sh` only stages and validates source. It does not compile or run
the simulator. `run_all.sh` compiles and runs the two CG cases, summarizes the
raw records, and applies strict result validation.

## Comparison boundaries

The matching SDK `run.py` paths are host-driven: each iteration launches device
phases and copies the current residual scalar to the host. Device cycles are
therefore implementation-level solver timings, not isolated SpMV throughput.
Wall time includes broader host and simulator work and is retained for
reproducibility, not used to rank the solvers from one observation.

Iteration counts must also be paired with work counts. In these implementations
CG uses one SpMV and two full-rectangle reductions per iteration; BiCGStab uses
two SpMVs and five reductions per iteration.

The frozen BiCGStab comparison records are:

- `square_5x5_z5`, run `20260720T093009Z`;
- `rectangle_4x6_z8`, run `20260720T093031Z`.

They are documented in
[`../007_official_bicgstab_f32/VALIDATION_20260720.md`](../007_official_bicgstab_f32/VALIDATION_20260720.md).

## Completed comparison

Both matched CG runs compiled, converged, passed fresh residual/backward-error
checks, and emitted `SUCCESS!`.

| Case | Solver | Iterations | Total SpMVs | Full-grid reductions | Device cycles | Device time (us) |
|---|---|---:|---:|---:|---:|---:|
| `square_5x5_z5` | CG | 9 | 10 | 19 | 53,065 | 62.4294 |
| `square_5x5_z5` | BiCGStab | 6 | 13 | 31 | 69,223 | 81.4388 |
| `rectangle_4x6_z8` | CG | 9 | 10 | 19 | 59,176 | 69.6188 |
| `rectangle_4x6_z8` | BiCGStab | 6 | 13 | 31 | 77,222 | 90.8494 |

CG used 23.342% and 23.369% less measured device time. The result is explained
by total work, not iteration count: a CG iteration uses one SpMV and two
full-rectangle reductions here, while BiCGStab uses two and five.

Read [`COMPARISON_RESULTS.md`](COMPARISON_RESULTS.md) for methodology, exact
residual/error values, interpretation, limitations, fingerprints, and evidence
links. The independent release assessment is in
[`VALIDATION_REPORT.md`](VALIDATION_REPORT.md). Open the self-contained
[`comparison/report/CG_vs_BiCGStab_SPD_report.html`](comparison/report/CG_vs_BiCGStab_SPD_report.html)
for the visual technical report.

Regenerate the audited comparison data with:

```bash
python compare_solvers.py
python make_report_artifact.py
```

The report's canonical input is `comparison/report/artifact.json`. Packaging
uses the Data Analytics portable-report builder; its known shared-reader QA
limitation is recorded in `comparison/report/QA.md`.
