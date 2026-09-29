# Stage B: bounds-fix candidate and native correctness preparation

Local preparation is complete. Sixty Stage-B tests pass, including independent source, numerical and harness reviews. No compiler, SDK runtime, simulator, VM connection or new PCG solve was used. No performance result was produced. The accepted Stage-A input artifacts and all original SDK sources remain unchanged.

## What changed

The source audit established that the five empty matrix blocks reach the reverse-index code; task gating does not skip them. Under unsigned wrapping semantics, the actual matrix has 17 remote-path out-of-bounds witnesses. The precise SDK-2.10 runtime treatment of unsigned underflow is still unobserved, so these are source-model witnesses, not failed device runs. The same source pattern is present in the checked current public upstream source.

A separate SDK-derived candidate replaces the reverse cursor's negative sentinel with a count of unprocessed columns. It checks that the count is positive before subtracting or indexing. Exactly two text regions in one source file change; the arithmetic body and ten other files remain byte-identical. The change is fully reversible. It is identified as a corrected SDK variant, never as the untouched official baseline.

The candidate passes 210 checks across all 105 actual blocks and both local-compute assignments, plus 1,792 exhaustive seven-column subset checks. These tests validate the modeled index order and bounds. They do not emulate fabric scheduling or establish compiled correctness. See [SOURCE_BOUNDS_REVIEW.md](SOURCE_BOUNDS_REVIEW.md).

## Numerical policy before observing SDK outputs

The exact reference uses rational arithmetic on the captured FP32 inputs. The conditional bound for each output is:

`|captured_FP32 - exact_dot| <= gamma_24 * sum_j |H_ij * p_j|`, with `u=2^-24` and `gamma_24=24*u/(1-24*u)`.

The depth follows the inspected arithmetic path: one product rounding, at most seven local accumulations, one north/south merge and at most fifteen output accumulations. Fused multiply-add is covered by this conservative count. Input-derived certificates exclude nonzero subnormal inputs/intermediates and bound overflow. All three frozen vector pairs pass those certificates. No SDK output was used to select or enlarge a tolerance.

The bound is conditional on target round-to-nearest behavior, correct transfers and single consumption of every coefficient. These remain device/source-lowering obligations. A numerical pass cannot waive an out-of-bounds access, race or missing execution evidence. Active signed zeros compare numerically; the actual inactive RHS requires positive-zero bits. See [NUMERICAL_CONTRACT.md](NUMERICAL_CONTRACT.md).

## Implemented host protocol

`native_harness.py` implements eight blocking scalar SpMV calls through an injected backend:

`early/0, early/1, middle/0, middle/1, late/0, late/1, early/0, early/1`.

The labels bind exactly to Stage-A iterations 1, 23 and 46. The protocol uploads the matrix once, initializes output once to the fixed FP32 sentinel 123.25, checks input echoes, preserves raw output before validation, and checks matrix/input immutability after each call. It never clears output between calls or retries. Malformed/nonfinite/echo failures stop immediately; finite numerical acceptance is checked after each two-RHS pair. Repeat bit equality is reported separately from numerical acceptance.

Tests use an explicit fake backend with historical ELL outputs. Those values test the orchestration and numerical checker; they are not SDK results. Independent review found and fixed two aliasing issues: a D2H destination could modify the expected echo, and a capture callback could modify data before validation. Both paths now have defensive copies and regression tests.

The module has no SDK import, network access, runtime CLI or endpoint option. A real simulator adapter, one-session load/run/stop lifecycle, timeout and durable per-call capture storage are still required. The design and exact source ABI are in [HARNESS_REVIEW.md](HARNESS_REVIEW.md).

`timing.py` additionally supplies a tested U48 decoder for a later timing stage. It reconstructs clock words as integers, handles a bounded wrap, applies the pinned synchronization convention, distinguishes local intervals from the rectangle envelope and rejects zero/uninitialized intervals. Its tests use synthetic clocks only. The correctness protocol does not acquire or analyze timing exports. Actual timing will require independently bounded acquisition, matched comparator boundaries and an instrumentation-overhead check.

## Accepted local artifacts

`preparation-v1/` preserves the separately named candidate source, its exact diff identity, source-model report, exact numerical oracles, historical-only host regressions, the fixed harness plan and copies of all Stage-B source/test/review files. `preparation.json` hashes every preserved file. Existing output directories are rejected. This is a local preparation snapshot, not a compiled image or launch receipt.

Reproduce from this directory:

```powershell
python -m unittest discover -p 'test_*.py' -v
python prepare_stage_b.py --output preparation-new
```

## Next bounded work

Implement the simulator-only adapter and durable captures, then qualify the exact compiler, derived source, architecture parameters, compiled resources and FP32 assumptions. The first native run should execute the fixed correctness sequence with no timing comparison. Only a successful correctness result supports a subsequent matched native-kernel timing pilot.

PCG-ready redistribution of the 102 differently owned input elements remains a separate implementation. Larger genuine chemistry readiness is also unchanged. This correction and test preparation establish no solver speedup or publication novelty.

The user cancelled the immediate VM shutdown request. Do not stop it now. Tell the user when a VM is needed for the next experiment and when that work is complete so it can be stopped.
