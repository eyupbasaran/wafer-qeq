# Controlled local buffer-clear ablation

## Completed result

All six planned captures completed. The local analyzer reran the original scientific gates on every raw capture and passed package/input/build identity, bitwise science parity, timestamp bounds, and common-origin repeatability checks.

| Control implementation | Repeat 1 cycles | Repeat 2 cycles | Reduction vs baseline | Speedup |
| --- | ---: | ---: | ---: | ---: |
| Original scalar clearing | 1,196,301 | 1,196,301 | Reference | 1.0000x |
| Vectorized 210-lane clears | 870,085 | 870,085 | 27.2687% | 1.3749x |
| Vectorized 210- and 16-lane clears | 781,717 | 781,717 | 34.6555% | 1.5304x |

All 15 non-timing raw fields are bitwise identical across all six runs. Both repeats also have identical per-PE and gather timings after a single common time-origin alignment, preserving PE start skew. The stats remain `[43,41,43,0,0,0,6,7]`; no tolerance, numerical method, communication call, guard or trace write was removed.

This measures the existing correctness-audited control on CHO105 frame zero, 105 PEs, in the Fabric Simulator. The added phase profiler is disabled; existing audit and gather traces remain. The 34.6555% cycle reduction is a measured implementation improvement. It does not establish an algorithmic novelty, larger-system result, or physical hardware speedup.

Complete evidence is in `evidence-complete-v1`: 447 hash-verified files, archive SHA-256 `f10b44d1f69e73ca35ac8a5d2fac5f84f0d072434c3dda4a8e7991a11aa5fdda`. The partial `evidence-v1`, original controller failure and all earlier captures are preserved. The fresh repeat controller completed successfully; no capture was retried.

Outputs: `analysis-v1/analysis.json`, `analysis-v1/comparisons.csv`, and `figures-v1/solver_cycles.png` / `.svg`. The exported PNG was visually checked for values, labels, axes, caveats and clipping. `INDEPENDENT_REVIEW.md` records the separate review. Existing presentations and frozen source files were not edited.

Next: follow `MATCHED_PATH_NEXT_TEST.md` to compare both old communication paths with the same optimization. The current campaign tested only the control path. The later ownership/halo design is in `../MULTIROW_DESIGN_REVIEW.md`.

## Source transformation

`build_candidates.py` reads the two original, uninstrumented M3 sources from
`../package-v1/repo/experiments/006_cho105_sparse_wse`. Both source hashes and
lengths are pinned in the generator and reconciled with package-v1's manifest.
Mutable workspace originals and the profiling-enabled derivative are not inputs.

```
python -B build_candidates.py --output-root <fresh-output-directory>
python -B test_build_candidates.py
```

The output contains two independent PE/layout pairs:

- `vector210` changes the two 210-element `global_vector` clearing loops.
- `allbuffers` makes the same changes and also changes `zero_collective()`'s
  16-element clearing loop.

Each replacement uses a contiguous `mem1d_dsd` and synchronous
`@fmovs(dsd, @as(f32, 0.0))`. Descriptors are declared after their underlying
arrays. The full buffers are cleared; all owner writes, signed-zero predictor
handling, nonfinite checks, trace writes, collective calls and entrypoint exports
remain in their original order. No asynchronous work, precision conversion,
buffer alias, reduced clear length or instrumentation is introduced.

Each pair has distinct filenames. Deploy it beside the same frozen allreduce
library and compile with the original layout parameters. Use `solve_control` for
measurement. The generated manifest contains source identities, output hashes,
the exact replacement ledger and required downstream validation. Unified patch
files make every source change reviewable. Reversing the recorded operations
must reconstruct the frozen original bytes exactly.

Offline checks validate source transformations and no-clobber behavior only.
Compilation and capture validation were separate requirements, now completed
as reported above. The low-address ELF inventory is recorded in
`elf-sections-v1.json`; it is not a complete stack/DSR-liveness proof. Vector
fill is an ordinary baseline optimization, not a research-novelty claim.

Relevant official interfaces:

- [DSD memory vectors](https://sdk.cerebras.ai/csl/language/dsds)
- [Scalar-source fmovs/mov32 builtins](https://sdk.cerebras.ai/csl/language/builtins)
- [Compiler-managed DSR allocation](https://sdk.cerebras.ai/csl/language/dsrs)

## Measurement campaign

The user asked to continue after the first profiling results. This fresh experiment preserves every earlier source, presentation and capture. It compares six uninstrumented simulator captures in the order baseline/vector210/allbuffers/allbuffers/vector210/baseline. Each arm changes only the listed source loops; all are driven by the unchanged frozen `run_profile.py` in its `original` capture-ABI mode. Arm identity is bound separately by source and compiled-tree hashes.

Remote namespace: `/home/ubuntu/qeq-zero-fill-20260905-v1`. The file-backed worker was launched as PID 4526. It waits for the preceding profile repeats to finish, verifies those raw captures, compiles three distinct images, and runs each planned capture at most once. It stops on failure without retry or cleanup. No physical device endpoint is used.

Package SHA-256: `8d760c679388702f18a268d494652514b9e8dc22e5e9be578e420a79c39ae956`; package-manifest SHA-256: `60e46123e5763670f0340f0fedc6a4b5284c3292198407eb326b0395d449e4a3`. All 148 packaged file hashes were verified after upload. Local launch intent and transport response are preserved separately.

Check the remote `launcher.log`, `completed.json`, and `failure.json` before any follow-up. Never relaunch a started capture based on an ambiguous SSH response.

Once the remaining repeats complete, use a fresh snapshot (the partial `evidence-v1` is preserved):

```
python -B profiling_20260905/zero_fill_v1/retrieve_zero_fill.py --snapshot-name evidence-complete-v1
python -B profiling_20260905/zero_fill_v1/analyze_zero_fill.py --root profiling_20260905/zero_fill_v1/evidence-complete-v1 --package-root profiling_20260905/zero_fill_v1/package-v1 --output profiling_20260905/zero_fill_v1/analysis-v1
python -B profiling_20260905/zero_fill_v1/plot_zero_fill.py --analysis profiling_20260905/zero_fill_v1/analysis-v1 --output profiling_20260905/zero_fill_v1/figures-v1
```

The analyzer reruns the original scientific gates locally for all six raws, checks bitwise science parity, validates common-origin timing repeatability, and verifies all retrieved compiled-tree bytes. The plot must be inspected before sharing. Two deterministic repeats are a reproducibility check, not a hardware confidence interval.

## Critical interpretation

The prior profile's 27.14% preparation share is not a zeroing-only measurement: owner placement and trace/audit operations remain in that category. Full-solver savings, if any, must be measured independently. Changes in arrival times can also alter collective waiting, so kernel-level subtraction is insufficient.

A successful fill optimization strengthens the baseline used for later communication experiments. The custom communication paths have not been remeasured with this change, and their ranking must not be inferred from this control-only comparison.

## Initial capture observation (repeat validation pending)

The first baseline capture passed at 1,196,301 cycles. The first `vector210` capture passed the original scientific validator at 870,085 cycles: 326,216 fewer cycles, a 27.2687% reduction and 1.3749x speedup. The remaining captures and local cross-arm bitwise comparison are still pending at this observation point. This paragraph records the initial observation and is not the final six-run result.

## Controller correction after three successful captures

The first `allbuffers` capture passed at 781,717 cycles. Before capture 3 started, the original controller stopped: it compared a post-runtime build directory with its pre-runtime whole-tree hash. First load had added three SDK support ELFs. This was an error in the controller's identity check; the completed captures themselves succeeded.

The partial snapshot `evidence-v1` contains 420 hash-verified files (archive SHA-256 `a27f31113241efad074ff8e8f8a2088e8e73dbde5582268ef522241b56466eba`). It preserves the original failure record, all three results, and all three full builds.

`reconciliation-v1/materialization_reconciliation.json` records a read-only reconstruction. Excluding exactly `generated/MEMCPY_XY_ROUTES.elf` (824 bytes), `generated/coord.elf` (2,328 bytes), and `generated/default.elf` (52,720 bytes) from hashing reconstructs each original 123-file compiled-tree hash. The complete 126-file tree matches each first capture's recorded post-load hash. These three files have identical SHA-256 values across all arms. No file was removed or altered to make the check pass.

The fresh `repeat-control-v1` worker (PID 6579 at launch) rechecks all packaged files, exact added-file identities, reconstructed pre-load hashes, full post-load hashes, and preserved result/raw hashes before running only `3-allbuffers`, `4-vector210`, and `5-baseline`. It checks the relevant post-load hash again before every capture. There is no recompilation or repetition of captures 0–2. Its launch payload SHA-256 is `b1a6f097d22acf5d0ecb249d15cdee9f78336321b2e9ae268e6717c8ba014e40`.

The original controller, manifest, failure record, package and partial local snapshot are preserved. A successful completion record belongs to the fresh controller and does not erase the earlier failure.
