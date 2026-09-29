# Qualified inputs for an official SDK SpMV comparison

The host adapter passes all 44 local tests. It preserves the exact frozen CHO105 operator and three recorded two-column search-vector states in the pinned official SDK representation. This is preparation for an external comparison. No compiler, SDK runtime, simulator, new PCG solve, VM connection or performance measurement was used in this stage.

## What is complete

- Source: eleven official files pinned to release-branch commit `06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1`; source bytes remain unchanged. Six authenticated host functions are loaded without importing the stock driver or SDK.
- Input: frame-zero H from the accepted R1 capture, with all 4,253 stored coordinates and their FP32 values retained. Fourteen coordinates have numerical value zero; mathematical nnz is 4,239.
- Cases: recorded iterations 1, 23 and 46. Each contains two RHS columns; iteration 46 includes the actual inactive positive-zero first column. These are three vector states of one matrix, not three chemistry datasets.
- Validation: matrix coordinates and values, CSR/CSC conversion, official packed buffers, transport-word layouts, ownership maps and both RHS bits round-trip exactly. Local diagonal-first FP32 products match historical products bitwise. Decoded transport inputs reproduce independently computed FP64 references.
- Failure tests: source tampering, malformed coordinates, zero elimination, coefficient-bit changes, ownership/wire mistakes and attempts to reuse an output namespace are rejected.

The complete design and permitted conclusions are in [CONTRACT.md](CONTRACT.md). Data scale prerequisites are in [DATASET_READINESS.md](DATASET_READINESS.md). Neither document authorizes an external run or acquisition of new chemistry data.

## Consequences for the comparison

| Item | Verified host finding | Consequence |
|---|---|---|
| Matrix ownership | SDK uses 2D blocks; current R1 owns complete rows | Equal PE geometry does not imply equal ownership |
| Input ownership | 102 of 105 elements change owner; 204 logical FP32 values for two RHS | PCG-ready measurement must include redistribution; these counts are not routed traffic or cycles |
| Output ownership | SDK output matches current R1 ownership | No output-owner change is required for this geometry |
| Empty blocks | Five of 105 SDK blocks are empty | Qualify the source's reverse unsigned-index path before runtime |
| Memory model | Official listed-array estimate is 1,086 bytes/PE for a single-RHS kernel | Compiled code, stack and full integration resource fit are still unknown |

The stock SDK driver also substitutes random matrix values by default and reports numerical failures by printing. The adapter avoids those paths. The future driver must use the actual captured inputs and an independently specified fail-closed numerical gate.

## Remaining work

1. Resolve the unsigned reverse-index concern and design a bounded correctness qualification for empty blocks, repeated calls and the inactive column. A source concern alone does not establish an SDK defect.
2. Specify the order-aware numerical bound before observing new SDK outputs. Different reduction ordering makes historical ELL bit parity unsuitable as a default device acceptance rule.
3. Implement the native two-call component harness, then separately implement device-resident PCG-input redistribution. Match checking and timestamp boundaries with the comparator.
4. Verify compiled resources and correctness before measuring cycles. A kernel win would still require complete time-to-accuracy and larger genuine systems to support the research claim.

R1 unrolling, broad geometry sweeps and new communication variants remain lower priorities until this external comparison is qualified. No speedup or publication claim follows from these local tests.

## Reproduce locally

From this directory, using a Python environment with NumPy and SciPy:

```powershell
python -m unittest discover -p 'test_*.py' -v
python qualify_inputs.py --output qualification-new
```

The writer requires a fresh output directory. It captures source bytes before the checks, verifies that they remain unchanged afterward, and preserves them under `sources/`. It performs all input checks in memory first, writes two NPZ artifacts with exclusive file creation, verifies the bytes, and writes `qualification.json` last. Existing evidence is never replaced. A failed write leaves its partial namespace for inspection; no cleanup is performed by the writer.

The accepted local artifacts for this checkpoint are in `qualification-v1/`. `qualification.json` records parent evidence hashes, upstream identity, local source hashes, artifact hashes, library versions, all ownership mappings and the open device gates. The `parent_y` fields in the payload are historical outputs used to test layout conversion; they are not results produced by the SDK kernel.

## Operational status

This checkpoint required no VM. The preceding VM shutdown request remains unverified because AWS required sign-in; this stage does not assert that the instance is stopped. Existing experiments and user-edited presentation versions remain untouched.
