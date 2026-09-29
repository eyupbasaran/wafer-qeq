# Experiment 010: BiCGStab with `collectives_2d`

## Outcome

This experiment is complete and validated on the Cerebras SDK 2.10.0 WSE-3 simulator.

It answers two questions:

1. The normal `collectives_2d` API operates along one PE dimension at a time. An `mpi_x` operation is confined to a row, and an `mpi_y` operation is confined to a column. A primitive therefore does not run across a 2D square or rectangle, and the API does not provide a single native rectangle-wide all-reduce call.
2. An experiment-local scalar sum-all-reduce adapter was built from the normal SDK primitives and integrated into a separate f32 BiCGStab variant. On all four controlled cases, the SDK example's All-Reduce backend was faster.

The rectangle-wide operation in the new variant is:

```text
reduce across every row (x)
  -> reduce the row sums down the helper column (y)
  -> broadcast the total along the helper column (y)
  -> broadcast the total back across every row (x)
```

This is a newly implemented adapter in this experiment, not a new native SDK collective and not a modification to the installed `collectives_2d` library.

## Headline results

The compute grid was fixed at 4 x 6 PEs. Only the local z length and resulting global matrix order changed. Both backends converged in six iterations and performed the same timed solver work: 31 reductions, 13 SpMVs, 36 iterative vector-update passes, and the same three initial residual vector passes.

| Local z | Matrix order | SDK cycles | `collectives_2d` cycles | c2d / SDK | c2d overhead | SDK runtime | c2d runtime |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 96 | 63,775 | 105,511 | 1.6544 | 65.4% | 75.029 us | 124.131 us |
| 8 | 192 | 79,122 | 120,759 | 1.5262 | 52.6% | 93.085 us | 142.069 us |
| 16 | 384 | 109,839 | 151,268 | 1.3772 | 37.7% | 129.222 us | 177.962 us |
| 32 | 768 | 171,257 | 212,259 | 1.2394 | 23.9% | 201.479 us | 249.716 us |

Runtime is derived from device cycles at 850 MHz. Compilation time and simulator wall time are not the benchmark metric.

The absolute gap stayed nearly constant at 41,736, 41,637, 41,429, and 41,002 cycles. The relative gap shrank as local SpMV and vector work grew, which is consistent with a roughly fixed collective penalty being amortized by more local work. This is an interpretation of four observations, not a fitted performance model.

## What is in this directory

- [`DESIGN.md`](DESIGN.md): collective scope, queue constraint, helper-column design, and BiCGStab component map.
- [`RESULTS.md`](RESULTS.md): numerical and performance results, validation gates, and limitations.
- [`variants/collectives_2d/src`](variants/collectives_2d/src): the separate normal-`collectives_2d` solver variant and adapter.
- [`variants/sdk_allreduce/src`](variants/sdk_allreduce/src): the matched SDK All-Reduce control variant.
- [`common/run_spd_backend.py`](common/run_spd_backend.py): byte-identical host driver used by both variants.
- [`input_problem_contract.json`](input_problem_contract.json): pinned matrices, right-hand side, topology, tolerance, and fingerprints.
- [`experiment_contract.json`](experiment_contract.json): collective topology, queue assignments, work accounting, and timing definition.
- [`cases.tsv`](cases.tsv): the four controlled cases.
- [`results/backend_summary.csv`](results/backend_summary.csv): all eight backend records.
- [`results/paired_summary.csv`](results/paired_summary.csv): four matched comparisons.
- [`results/validation.json`](results/validation.json): machine-readable validation receipt.
- [`setup-manifest.json`](setup-manifest.json): setup-time hashes of the SDK source, staged backend trees, common driver, input contract, and installed `collectives_2d` library. Its `simulator_started: false` field records the staging state when it was created, not the later final run status.

## Reproduction

The completed remote experiment lives at:

```text
/home/ubuntu/cerebras-lab/experiments/010_bicgstab_collectives_2d
```

For a clean copy of the experiment on a machine with SDK 2.10.0 configured in `/home/ubuntu/cerebras_env.sh`:

```bash
cd /path/to/010_bicgstab_collectives_2d
bash setup_remote.sh
bash run_all.sh
```

`setup_remote.sh` deliberately refuses to overwrite an existing `worktree`. `summarize_results.py` also deliberately rejects duplicate successful records for a case/backend key. A full independent repeat should therefore start in a fresh experiment directory or with the previous directory safely archived outside the new run path.

To validate one clean result set again without compiling or simulating:

```bash
python3 summarize_results.py --experiment-dir .
```

Expected terminal result:

```text
Validated 8 backend records and 4 pairs.
```

## Bottom line

The normal API has been integrated and tested successfully. It can implement the required global scalar sums, but only through explicit row/column composition. Under this integration and these controlled simulator cases, the SDK example's dedicated All-Reduce is the faster backend in every case.
