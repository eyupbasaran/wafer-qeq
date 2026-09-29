# Independent arithmetic model and stage replay

10 September 2026. Local synthetic preparation only. No source matrix or saved
scientific vector was evaluated, and no compiler, simulator or SSH was invoked.

The scalar oracle implements finite binary32 addition/subtraction/multiplication
using exact signed integer dyadics and nearest/ties-to-even rounding. NumPy is
used only as the independent subject in tests and for array transport/schema in
the replay helper. Every Neumaier correction is separately rounded. Both
directions retain sum/correction until the explicit ordered merge
`[sumN, correctionN, sumS, correctionS]`; only its finalized FP32 result is sent.
Owner accumulation follows the actual logged arrival order and is finalized once.
Ordinary mode bypasses correction and has no extra final `+0` operation.

`replay_native(inputs, global_vector_bits, raw, geometry, capacities, mode,
expected_coordinate_bits=None)` audits a work=1 epoch. Arrays have logical
`[y,x,word]` order. The input vector is a one-dimensional uint32 array. The raw
mapping must contain directional_history, owner_arrivals, owner_final_state,
arithmetic_status and y_local_buf. Matrix inputs retain the original `input_`
names. The caller authenticates all files and converts returned wire layout.

For the new fixture, construct the optional mandatory-in-the-caller canonical
coordinate mapping from the independently qualified source_rows, source_columns
and source_value_bits arrays, converting each element to a Python int. This
binds every decoded native CSC coordinate and coefficient independently of the
observed arithmetic. The helper does not read paths or authenticate files itself.

Replay checks all active directional sums/corrections/partials, unused poison,
actual local-direction branch, product and merge counts, the expected partial-value
multiset at each output owner, observed owner order, prefinal owner sum/correction
and final output bits. Logs contain direction, row and value rather than a source
PE identifier. Equal-valued partials therefore cannot distinguish particular
duplicated/missing source identities. It does not infer an inter-PE arrival order.
Empty-coach protocol completion, epoch identity, input echoes and transport
custody remain the parent driver/actual-evidence audit's responsibility.

All replayed actual primitive operations run under a strict normal-or-zero
contract. Subnormal operands and exact nonzero intermediate results below
2^-126 fail, even when their rounded representation would be zero. This avoids
assuming an unqualified device FTZ/subnormal behavior. Descriptive exact-dyadic
Hx error is calculated separately; no former gamma34 rule or improvement
requirement is imported.

Synthetic tests cover rounding ties, signed zero/subnormals, cancellation,
empty streams, resets, separately rounded products, directional merge, ordinary
bypass, complete coordinate/stage replay and corruptions. A constructed example
shows that compensation with one-word partials can be less accurate than
ordinary summation when ordinary local errors happen to cancel. Successful
arithmetic qualification therefore does not imply numerical superiority.

Preserved receipts:

- tests-v1: nine scalar groups passed; 0.109375 CPU seconds, 0.109158 internal
  wall seconds; command wall0.362112 seconds.
- tests-v2: all twelve scalar/stage groups passed; 0.125 CPU seconds, 0.121692
  internal wall seconds; command wall0.419547 seconds. The second invocation
  also removed unused directional finalization from the replay work ledger.
- tests-v3: thirteen groups passed; 0.125 CPU seconds, 0.117021 internal wall
  seconds; command wall0.412227 seconds. Source review corrected status[7] from
  row count to one finalization-function invocation. The previous draft is
  preserved in draft-v1; the new three-owned-row test accepts 1 and rejects 3.
- tests-v4: sixteen groups passed; 0.65625 CPU seconds, 0.677803 internal wall
  seconds; command wall0.901924 seconds. Added safe-path/archive controls and a
  complete shape-only ten-epoch fake capture: 269 operations, 229 raw records,
  231104 staging words and eight work replays. A missing operation receipt is
  rejected before another replay. This is synthetic orchestration coverage,
  not validation of a real dataset or device result.

No failed invocation or source-case evaluation occurred. The combined commands
were comfortably within the ten-second component allowance. Test receipts bind
the actual source bytes; old receipts are unchanged.

## Saved-evidence entrypoint

`audit_saved.py` requires explicit evidence, launch, package and driver paths,
their required SHA-256 pins, and an exclusive output directory. It authenticates
the package/retrieval closure, launch/process disposition, all fixed capture
operations, matrix/input echoes and raw field schemas before accepting the
independent stage replay. It recomputes the same-root 48-bit clock differences;
arithmetic errors remain descriptive. The pinned production driver's pure
protocol validator and the packaged read-only ELF inspector are reused and
disclosed. No SDK entrypoint is called by the audit. The parent must wrap an
actual invocation in its 120-second process watchdog; actual invocation has not
been performed as part of these synthetic tests.
