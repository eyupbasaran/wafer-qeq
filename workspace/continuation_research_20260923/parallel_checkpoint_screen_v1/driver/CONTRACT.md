# One-checkpoint ordinary-H screen driver

This is an accuracy-only screen using the existing 40-by-25 compiled operator.
It does not run a QEq solver, qualify the current 50-by-30 implementation, or
establish a performance improvement. No CSL source or compiled binary changes.

## Entry point and package

Package `driver.py`, `operator_driver.py`, and `protocol_validation.py` together.
Invoke **only `driver.py`**. The derived helper retains its historical standalone
CLI for reversible source comparison; it is not the screen entry point.

```
python -B driver.py --build BUILD --matrix-fixture MATRIX_INPUT_DIR \
  --checkpoint-fixture NATIVE_INPUT_DIR --fixture-manifest-sha256 SHA256 \
  --compile-receipt COMPILE_RETRIEVAL_MANIFEST \
  --checkpoint-update 55 --output FRESH_OUTPUT
```

The initial operation selects update 55. Updates 48 and 54 are additional frozen
inputs supported by the driver, not an instruction to execute them automatically.

The native binary enforces consecutive epochs 1..4 with modes 0,1,1,0. It cannot
accept three consecutive ordinary inputs in one session. Each permitted screen
therefore needs a fresh SDK session/process, one epoch-1 mode-0 call, and its own
exclusive output directory. The driver has no retry or multi-input loop.

## Bindings and transfers

- Retained compile receipt SHA-256:
  `f3d326eefeb0f9dd548ffcabf51b6a7b654cc9324f755e0c4b850c190c888f72`.
- The complete initial build inventory is checked against that receipt. Original
  compiled files are rechecked after SDK shutdown; any new SDK auxiliary files
  remain the outer custody controller's responsibility.
- The original matrix fixture remains byte-pinned. The driver performs no matrix
  H2D. Prefix echoes cover only the first min(16, extent) words per symbol/PE;
  they do not claim complete device-matrix persistence.
- The input-only native manifest and NPZ are authenticated. All three frozen
  vectors are checked as finite normal-or-zero FP32 bit patterns; exactly one is
  selected and uploaded through `row_input_bits`.
- Every inherited protocol/input/control readback is retained, including the
  same-root timing words required by the existing completion checks. These do
  not supply a timing-performance claim.

## Outputs and pass semantics

`PASS_CHECKPOINT_SCREEN_PROTOCOL_ONLY` requires one completed ordinary operation,
successful inherited protocol checks, SDK shutdown, and preserved original build
files. It is not numerical acceptance.

The independent numerical-audit interface is `outputs.npz`, containing exactly:

- `checkpoint_updates`: int32[1], here `[55]`;
- `hq_permuted`: float32[1,3000], copied from the captured output bits.

`execution-manifest.json` binds the fixture manifest, selected q words, compile
receipt, capture manifest and output NPZ. It reports `protocol_pass: true`, while
`native_execution_proven` remains false until an independent custody review.
Numerical results and native-execution custody must both be reviewed separately.
The complete raw snapshots and operation journal remain authoritative evidence.

On a protocol/readback/stop failure, the driver preserves available evidence and
does not emit a successful numerical candidate. The outer controller owns runtime
deadlines, known termination, retrieval, acknowledgement and process isolation.

## Local verification

`derive.py` documents exact reversible replacements from pinned parent helpers.
`tests-v2` records 17 passing offline tests, including the actual frozen input
and complete retained build hashes, synthetic single-call SDK plumbing, rejection
paths, partial readback preservation and shutdown failure. These tests do not
import a real SDK, evaluate H products, compile, or contact the VM.
