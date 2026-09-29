# SDK continuous two-H harness

This harness targets only `sdk_bridge_source_v1/candidate-v2` and the frozen
q55/q48 SDK fixture. Local synthetic tests pass; they do not establish compiled
fit, repeated native-call correctness, native results, or performance. No SDK,
compiler, simulator, SSH or VM operation was performed to test these files.

## Portable payload and session

Only `driver.py` and `contract.py` are portable harness code. Package the exact
fixture `manifest.json` and `inputs.npz`, plus the retained packed matrix archive
as `matrix.npz`. The latter is used for prefix expectations and is never uploaded.
Its historical `global_rhs_bits` array is unused. Do not package `audit.py`,
`test_harness.py`, synthetic artifacts, or the local numerical oracle.

The driver accepts `--build`, `--fixture`, `--output`, `--admission`,
`--admission-sha256`, and `--arm sdk`. It requires a fresh output directory,
the exact actual compile admission, and its closed compiled inventory. It requests
one SDK constructor/load/run/start/stop and exactly two uploads (`input_bits`,
`run_config`). Simulator threads are 5 and trace output is disabled. There is no
retry or intervening host operation between the two internally sequenced H calls.
Every operation is logged; failed reads and stop failures cannot pass.

The fixed plan has 63 all-owner D2H transfers: 12 initial, 2 prepared input
echoes, and 49 final. They contain 665,000 widened u32 wire words (2,256,000
logical data bytes). All raw wires are preserved, including the upper wire bits
of u16 transfers. Each raw file is joined to the saved decoded and aggregate
captures by the local audit. Additional readback time is outside the primary
device clock but still consumes experiment wall time.

All 40 dynamic symbols are returned, including both output/input/transpose and
status histories. Each epoch must have exact native/body/wrapper/transposition
statuses on all 1,000 PEs. Fourteen collectives, two native entries/completions,
two saved outputs, cold initialization and all terminal working fields are
mandatory. Receipt or epoch counts alone cannot establish success.

The nine matrix arrays are sampled before and after: six 16-element prefixes
and three complete scalar counts per PE. Full initialized matrix correctness
requires the separately authenticated all-1,000-ELF/9,000-object gate. Transpose
plan proof is authenticated source replay, **not direct compiled-plan proof**.
Neither source replay nor prefix readback establishes runtime placement or full
matrix persistence. Unread tail bytes remain unobserved.

## Local numerical and custody audit

`audit.py` accepts `--capture`, `--fixture`, `--matrix`, `--admission`,
`--admission-sha256`, and fresh `--output`. `--matrix` is the exact retained
`continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/input-v1/arrays.npz`.
The fixture must additionally contain `oracle-LOCAL-ONLY.npz`, which stays local.

The audit inverse-maps both seed-0 output vectors into original-index order.
Each of the 6,000 finite normal-or-zero FP32 outputs must satisfy the exact
rational bound

`|output - exact dot| <= 117 / (2^24 - 117) * exact absolute-product sum`.

Input bits, inverse permutations and the exact frozen oracle are authenticated.
This accepts the SDK's ordinary accumulation order; it does not impose bitwise
Neumaier equality. The full two-H QEq solver has not been executed by this harness.

`contract.verify_session(value)` checks closed counts and flags, explicit evidence
limits, and admission identity grammar. Its provenance fields are assertions
until the external custody checker replays the actual byte-bound compile/runtime
receipts, process and fatal-marker evidence, source/ELF proof, and actual ACK.
The local audit therefore returns `PASS_LOCAL_SDK_TWO_H_RAW_AUDIT_PENDING_OUTER_CUSTODY`
with `native_execution_proven=false`. No local result alone can promote a run.
The external stdlib supervisor can use an equivalence-tested session-verifier
mirror; importing this NumPy contract into `/usr/bin/python3` is unnecessary.

## Clock scope and interpretation

The primary root bracket is BOOT root-before-broadcast through the second DONE
root-before-broadcast. Initial BOOT reduction, final DONE broadcast/final history
retention, host transfers and compilation are excluded. Both output copies and
the first historical copy are inside; the final historical copy is outside.
This extra SDK instrumentation is visible and cannot be described as pure
native-kernel cost. The two READY-to-DONE root intervals are secondary diagnostics.

Ten local stamps per PE are checked using 48-bit modular differences only. Native
entry-to-callback includes communication and arithmetic; it is not a row-only
phase. No unsynchronized cross-PE subtraction or sum of per-phase maxima is
presented as the observed common total. The source fault model trusts
authenticated immutable matrix/transpose data and excludes arbitrary
post-admission static-memory corruption; it is not equivalent to the old debug
policy.

## Retained test evidence

`tests-capture-v1` records ten passing local tests in 2.87 seconds wall time.
`synthetic-artifacts-v1` preserves a clearly labelled mocked positive raw session,
failed-read and failed-stop sessions, and a synthetic admission. These must not
be copied into an actual runtime namespace or used as custody/ACK evidence.
Tests cover both epochs, all status families, diagonal/non-diagonal transposition,
all static-prefix families, input echoes, clock wrap and wrong-root clocks,
finite/invalid numerical mutations, malformed permutations, transfer geometry,
wrong policies, missing custody identities, and failed read/stop without retry.

The tests do not simulate asynchronous CSL scheduling, validate compiled address
placement, or prove the native module can run twice. Those remain native gates.
