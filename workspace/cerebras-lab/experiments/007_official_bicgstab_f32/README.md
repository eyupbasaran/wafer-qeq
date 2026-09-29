# Official f32 BiCGStab experiment

This experiment stages and runs the Cerebras SDK 2.10.0 `benchmarks/bicgstab`
example on the fabric simulator. Both prepared configurations were compiled and
successfully run on July 15, 2026, then independently reproduced on the current
remote host on July 20, 2026.

The SDK example uses f32 vectors and a sparse matrix generated from a 3D
7-point stencil. One local z-vector is stored on every PE in an `m`-by-`n`
core rectangle, so the global linear-system order is `N = m * n * zDim`.
The deterministic coefficients used by the two official-driver baselines form
an SPD operator. A third, dedicated case now uses unequal west/east coefficients
to exercise a genuinely nonsymmetric matrix while preserving the baseline's
symmetric part.

## Prepared cases

| Case | PE rectangle | PEs | zDim | Matrix order | Maximum iterations |
|---|---:|---:|---:|---:|---:|
| `square_5x5_z5` | 5 x 5 | 25 | 5 | 125 | 20 |
| `rectangle_4x6_z8` | 4 x 6 | 24 | 8 | 192 | 20 |

Both cases use the example's zero initial guess, deterministic right-hand side,
stencil coefficients, and stopping tolerance `1e-3 * ||b||_2`. Both the host
reference and WSE simulator reached the tolerance in 6 iterations for each case.
See [RESULTS.md](RESULTS.md) for the recorded measurements.
See [VALIDATION_20260720.md](VALIDATION_20260720.md) for the current-host
provenance, raw-record hashes, and independent validation gates.

The dedicated `nonsymmetric_4x6_z8` case also converged in 6 iterations. See
[NONSYMMETRIC_RESULTS.md](NONSYMMETRIC_RESULTS.md) for its construction,
matrix-property proof, accuracy results, timing, and evidence hashes.

## Prepare the remote machine (does not run BiCGStab)

```bash
cd ~/cerebras-lab/experiments/007_official_bicgstab_f32
chmod +x setup_remote.sh run_case.sh run_all.sh run_nonsymmetric.sh
./setup_remote.sh
```

`setup_remote.sh` sources `/home/ubuntu/cerebras_env.sh`, verifies the compiler
and runtime, locates the matching SDK examples, and copies the official
BiCGStab source plus its `allreduce` and `stencil_3d_7pts` dependencies into an
ignored local worktree. It does not compile or start the simulator.

Override discovery when necessary:

```bash
CEREBRAS_ENV_FILE=/path/to/cerebras_env.sh \
CEREBRAS_EXAMPLES_ROOT=/path/to/csl-extras/examples \
./setup_remote.sh
```

## Run or repeat

Run both cases sequentially:

```bash
./run_all.sh
```

Run the dedicated genuinely nonsymmetric case:

```bash
./run_nonsymmetric.sh
```

Or run one named case from `cases.tsv`:

```bash
./run_case.sh square_5x5_z5 5 5 5 5 20 1
```

Each invocation gets a timestamped directory below `results/<case>/`. It
contains the exact command, metadata, compiler/simulator output, exit status,
wall time, generated ELF artifacts, and simulator traces. `run_all.sh` also
creates `results/summary.csv` and `results/summary.md`, then independently
checks every summary field against the raw logs with `validate_results.py`.
`run_nonsymmetric.sh` uses its own driver, results namespace, case table, and
strict nonsymmetry validation so it cannot be confused with the baseline data.

The summary records:

- whether the SDK success marker was present and whether the residual met the
  solver tolerance;
- matrix shape and nonzero count;
- iterations and final residual norm;
- recursive residual norm, independently recomputed infinity-norm backward
  error, and WSE-versus-host solution discrepancy;
- measured device cycles/runtime and end-to-end wall time.

## Static findings

See [ANATOMY.md](ANATOMY.md) for the collective topology and the mapping of
BiCGStab's SpMVs, AXPYs, dot products, and global reductions to the SDK source.
