# Portable ABI29 CHO105 capture driver

Local preparation only. No SDK runtime, simulator, network operation or real
admission was executed/created by this author. The eleven local tests use an
explicit fake SDK and block subprocess/network APIs. A fake capped result is
deliberately captured to test that collection never implies a solved system.

`FREEZE.json` binds the two portable files. The driver follows the custody
structure of the preserved SDK compensated driver
(`0d9b5d416a28b92a98ecae08ff7505f1d85adb9e07b8df4271bca3c0293ecc38`)
and complete resident ABI27 driver
(`a9815d1d09a761d5224d9b60f1e805085d20b55cb757d43cf61f11de9e61c67a`).
No previous source/arithmetic/runtime admission is inherited.

## Invocation and payload

```
driver.py --build BUILD --fixture FIXTURE --output FRESH_CAPTURE \
  --admission ADMISSION --admission-sha256 SHA256 --arm sdk
```

The portable payload is `driver.py` plus `contract.py`. The fixture directory
must contain exactly these three authenticated original candidate artifacts:

- `manifest.json`: the frozen ABI29 source candidate manifest.
- `inputs.npz`: exactly `pilot_input_bits[7,5,6]`, chi[3] and B[3] per PE.
- `matrix-arrays.npz`: all nine original native matrix arrays for readback checks.

Do not include `host-matrix.npz`, a local reference archive, saved charges, a
checkpoint, or any extra file in the fixture. Matrix arrays are never uploaded.
Only the single chi/B array is uploaded, then echoed, before one `start`.

## Admission and supervision

The driver requires exact-byte admission with schema
`cho105-sdk-resident-compile-admission-v1`. It binds the exact candidate, chi/B,
matrix archive, source inventory, complete actual build inventory, 35 compute
images, 315 initialized objects, reviewed source transpose plan, actual static
audit, compile receipt and actual ACK. The proof scope explicitly remains
`authenticated-source-replay-not-direct-ELF-plan-proof` for transpose ownership.

Source/build/evidence inventory keys are canonical relative names. The outer
preparer resolves evidence files relative to the admission directory and verifies
them. The driver validates the admission and every actual compiled file before
constructing SdkRuntime. Its source inventory must equal the pinned candidate.
The exact-35 count applies to `bin/*.elf`; other preserved I/O images stay in the
complete inventory. No artificial admission file is provided here.

The outer supervisor owns the absolute deadline, finite process timeout, process
identity, trace/fatal checks, retrieval and custody ACK. This portable driver
does not spawn a compiler, set a new research window, retry or stop the VM.
The existing simulator configuration remains five threads with trace suppression.

## Readback and honest status

Every exported array is captured initially and finally: 32 dynamic arrays and
all nine complete matrix families. A prepared chi/B echo adds one read, giving
83 D2H calls and 65,520 widened raw uint32 words. Every raw transfer and decoded
value is retained, including upper words of widened uint16 transfers and partial
wires if a read fails. Float arrays are stored as exact uint32 bit patterns.

Before launch, every dynamic export must be zero and every full matrix byte must
match. After launch, the same full matrix and immutable chi/B are checked. No
solver-reason, residual, charge, clock or numerical-consensus acceptance is done
here; failed/capped numerical outcomes are preserved for the independent auditor.

Outputs are `capture.json`, `capture.npz`, `raw/<read-key>.npz`, and `result.json`.
The operation/event census records one constructor, load, run, input H2D, start
and stop, plus all 83 reads. `PASS_CHO105_RESIDENT_READBACK_ABI29_ONLY` means a
complete clean host collection with static/input persistence, not a valid solve.
`native_execution_proven`, `full_solver_qualified`, `numerical_acceptance` and
`performance_claimed` remain false.

The independent auditor must use saved first p for first Hp, saved pre-P2
checkpoint q for raw last Hq, and terminal q for the original-operator endpoint.
No serial-Neumaier bitwise oracle or general gamma117 theorem is asserted here.

## Local verification

`python -B test_portable.py`: 11 tests PASS. Tests cover source-export completeness,
all dimensions/types, sole input H2D, single start, raw uint16 preservation,
initial-state failure before launch, partial transfer retention, full matrix
mutation, failed SDK stop, missing admission, duplicate/nonfinite JSON rejection,
and the explicit distinction between complete collection and numerical acceptance.

## Operand correction (28 September 2026, independent review)

The earlier auditor paragraph contains an operand error and is preserved as
review history. Phases20/21 apply P2 before `pilot_launch_h(1)`. The actual last
Hq operand is therefore final `row_input_bits`, equal to canonicalized post-P2
terminal q on a valid terminal. `pilot_snapshots[3:6]` is pre-P2 q and supports
projection-transition checking only. First Hp still uses saved first p.
The portable driver contains no numerical check using either assumption; its
frozen files and complete capture contract remain unchanged.
